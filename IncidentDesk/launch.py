"""Run the API and a local background consumer in one process."""
import threading,webbrowser
import agent,worker,uvicorn
if __name__=="__main__":
    port=int(agent.env("PORT","8000"))
    if not agent.ISSUER and not agent.env("ADMIN_TOKEN"):
        print("Temporary admin token:",agent.ADMIN,flush=True)
    threading.Thread(target=worker.run,daemon=True).start()
    if agent.env("OPEN_BROWSER")=="yes":
        threading.Timer(2,webbrowser.open,args=(f"http://127.0.0.1:{port}",)).start()
    uvicorn.run(agent.app,host=agent.env("BIND","127.0.0.1"),port=port)
