"""Exercise disposable Compose volumes and local Postman requests, then clean up."""
import json
import os
import secrets
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
PORTS = {"users":5001, "assets":5002, "vulnerabilities":5007}
COLLECTION = ROOT / "postman/Mohannad-Sprint2.postman_collection.json"

def collection():
    items = []
    for name in PORTS:
        for status in (400, 401, 403, 404, 500, 503):
            route = "/"+name
            method = "GET"
            if status == 400:
                route += "/register" if name=="users" else "/search"
                method = "POST" if name=="users" else "GET"
            if status == 404:
                route += "/99999"
            headers = [] if status==401 else [{"key":"Authorization","value":"Bearer {{regular}}" if status==403 else "Bearer {{admin}}"}]
            request = dict(method=method, header=headers, url="{{"+name+"}}"+route)
            if method=="POST":
                request["header"].append(dict(key="Content-Type",value="application/json"))
                request["body"] = dict(mode="raw",raw="{}")
            items.append(dict(name=f"{name} {status}", request=request, event=[dict(listen="test",script=dict(type="text/javascript",exec=[
                'console.log(pm.request.method, pm.variables.replaceIn(pm.request.url.toString()), pm.response.code, pm.response.text());',
                f'pm.test("HTTP {status}", () => pm.response.to.have.status({status}));',
                'pm.test("JSON message", () => pm.expect(pm.response.json().message).to.be.a("string"));']))]))
    return dict(info=dict(name="Mohannad Sprint 2 HTTP evidence",schema="https://schema.getpostman.com/json/collection/v2.1.0/collection.json"),item=items)


def main():
    secret = secrets.token_hex(32)
    env = dict(os.environ,JWT_SECRET_KEY=secret,LOGIN_RATE_LIMIT="2 per 2 seconds")
    ports = {name:port+13000 for name,port in PORTS.items()}
    env.update({name.upper()+"_PORT":str(port) for name,port in ports.items()})
    project = "mohdemo"+secrets.token_hex(4)
    compose = ["docker","compose","-p",project,"-f","compose.mohannad.yaml"]
    def run(args, capture=False):
        return subprocess.run(args,cwd=ROOT,env=env,check=True,text=True,stdout=subprocess.PIPE if capture else None).stdout
    def container(name, code, capture=False):
        return run(compose+["exec","-T",name,"python","-c",code],capture)
    def wait(name):
        for _ in range(60):
            try:
                with urlopen(f"http://127.0.0.1:{ports[name]}/health",timeout=1) as response:
                    if response.status==200: return
            except OSError:
                time.sleep(.25)
        raise RuntimeError(name+" did not become healthy")
    import jwt
    import requests
    def token(role, identity):
        return jwt.encode(dict(sub=identity,role=role),secret,algorithm="HS256")
    with tempfile.TemporaryDirectory() as temp:
        environment = Path(temp)/"local.json"
        values = {name:f"http://127.0.0.1:{port}" for name,port in ports.items()}
        values.update(admin=token("Security Administrator","1"),regular=token("Regular User","2"))
        environment.write_text(json.dumps(dict(name="Disposable lab",values=[dict(key=k,value=v,enabled=True) for k,v in values.items()])))
        def postman(names):
            args = ["postman","collection","run",str(COLLECTION),"-e",str(environment)]
            for item in names: args.extend(["-i",item])
            run(args)
        try:
            run(compose+["up","-d","--build"])
            for name in ports: wait(name)
            run(compose+["ps"])
            container("users", """from app import app, db, User, bcrypt
with app.app_context():
    for i, role in enumerate(('Security Administrator','Regular User'),1):
        db.session.add(User(id=i,full_name='Demo',username='demo'+str(i),email=str(i)+'@example.test',department='Lab',password_hash=bcrypt.generate_password_hash('local-fixture').decode(),role=role))
    db.session.commit()""")
            for name in ports:
                print("CONTAINER DNS",name,container("users",f"from urllib.request import urlopen; print(urlopen('http://{name}:{PORTS[name]}/health').read().decode())",True),flush=True)
            run(compose+["stop"])
            run(compose+["start"])
            for name in ports: wait(name)
            print("Users retained after restart:", container("users","from app import app, User\nwith app.app_context(): print(User.query.count())",True),flush=True)
            for i in range(4):
                if i==3: time.sleep(2.2)
                response=requests.post(values["users"]+"/users/login",json={"username":"demo2","password":"local-fixture"},timeout=4)
                print("Login attempt",i+1,response.status_code,response.json()["message"],flush=True)
                assert response.status_code == (429 if i==2 else 200)
            print("Asset readiness",requests.get(values["assets"]+"/ready").text.strip(),flush=True)
            postman([f"{n} {s}" for n in ports for s in (400,401,403,404)])
            for name in ports:
                def sql(statement):
                    container(name, f"import sqlite3; c=sqlite3.connect('/data/{name}.db'); c.execute({statement!r}); c.commit()")
                sql(f"ALTER TABLE {name} RENAME TO offline_fixture")
                try: postman([f"{name} 500"])
                finally: sql(f"ALTER TABLE offline_fixture RENAME TO {name}")
                run(compose+["restart", name])
                wait(name)
                code = f"import sqlite3,time; c=sqlite3.connect('/data/{name}.db'); c.execute('BEGIN EXCLUSIVE'); print('locked',flush=True); time.sleep(45)"
                lock = subprocess.Popen(compose+["exec","-T",name,"python","-c",code],cwd=ROOT,env=env,stdout=subprocess.PIPE,text=True)
                try:
                    assert lock.stdout.readline().strip()=="locked"
                    postman([f"{name} 503"])
                    if name=="assets":
                        response=requests.get(values[name]+"/ready",timeout=10)
                        print("Asset readiness during lock",response.status_code,response.text.strip(),flush=True)
                        assert response.status_code==503
                finally:
                    run(compose+["logs","--tail","12",name])
                    run(compose+["restart",name])
                    lock.wait(timeout=10)
                    wait(name)
                    if name=="assets":
                        response=requests.get(values[name]+"/ready", timeout=5)
                        print("Asset readiness after recovery", response.status_code,response.text.strip(),flush=True)
                        assert response.status_code==200
            run(compose+["logs","--tail","4"])
        finally:
            run(compose+["down","-v"])
if __name__=="__main__":
    main()
