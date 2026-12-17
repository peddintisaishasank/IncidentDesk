import os, tempfile, unittest, json
from unittest.mock import patch
from fastapi.testclient import TestClient
from dotenv import load_dotenv
with patch("dotenv.load_dotenv"),patch.dict(os.environ,{},clear=True):
    import agent as a

class Tests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        a.DB=folder.name+"/test.db"
        a.CLOUD=False
        a.READER="r"*32
        a.BANK="dev"
        self.enterContext(patch.dict(os.environ,dict(HINDSIGHT_API_KEY="test",GROQ_API_KEY="test"),clear=True))
        self.post=self.enterContext(patch.object(a.httpx,"post",side_effect=AssertionError("Unexpected network")))
        self.client=TestClient(a.app,headers={"Authorization":"Bearer "+a.ADMIN})
    def submit(self,s="TLS certificate expired"):
        return self.client.post("/incidents",json={"log":s}).json()
    def fake(self,*responses):
        a.CLOUD=True
        self.post.side_effect=[a.httpx.Response(code,json=data) for code,data in responses]
    def test_permissions(self):
        self.assertEqual(TestClient(a.app).get("/incidents").status_code,401)
        self.assertEqual(self.client.post("/incidents",headers={"Authorization":"Bearer "+a.READER},json={"log":"a"}).status_code,403)
    def test_duplicates(self):
        self.submit()
        self.assertEqual(self.submit()["hits"],2)
    def test_storage(self):
        i=self.submit()["id"]
        path="/incidents/"+i+"/review"
        self.assertEqual(self.client.post(path,json={"approve":True}).status_code,422)
        self.client.post(path,json={"approve":True,"resolution":"renewed cert"})
        self.assertEqual(self.submit()["report"]["history"][0]["text"],"renewed cert")
        a.BANK="other"
        self.assertEqual(self.submit()["report"]["history"],[])
    def test_reject(self):
        i=self.submit()["id"]
        self.client.post("/incidents/"+i+"/review",json={"approve":False})
        self.assertFalse(self.submit()["report"]["history"])
    def test_secrets(self):
        for s in ['password=hidden','Authorization: Bearer hidden','{"api_key":"hidden"}','user@hidden.org','redis://bob:hidden@host']:
            self.assertNotIn("hidden",a.clean(s))
    def test_failed_recall(self):
        self.fake((401,{}),(200,{"choices":[]}))
        r=self.submit()["report"]
        self.assertEqual(r["recall"],"HTTP 401")
        self.assertEqual(r["provider"],"offline")
        self.assertNotIn("Redis",str(self.post.call_args))
    def test_save_failed(self):
        self.fake((403,{}))
        self.assertEqual(a.retain("i","l","r"),"HTTP 403")
    def test_queued(self):
        self.fake((202,{"success":True}))
        self.assertEqual(a.retain("i","l","r"),"queued")
    def test_real_shape(self):
        answer=dict(hypothesis="expired",evidence="TLS",alternative="clock",checks="date",recommendation="review",sources=["abc"])
        self.fake((200,{"results":[{"id":"abc","text":"renew"}]}),(200,{"choices":[{"message":{"content":json.dumps(answer)}}]}))
        self.assertEqual(self.submit()["report"]["sources"],["abc"])
    def test_retry(self):
        self.fake((503,{}),(200,{"results":[]}))
        self.assertEqual(a.memory("x"),([],"no matches"))
    def test_limits(self):
        self.assertEqual(self.client.post("/incidents",json={"log":" "}).status_code,422)
        self.assertEqual(self.client.post("/incidents",json={"log":"a"*260000}).status_code,413)
        self.assertLessEqual(len(a.summarize("x"*90000)),6000)
    def test_dashboard(self):
        self.assertIn("Incident desk",self.client.get("/").text)
    def test_local_fallback(self):
        os.environ["OLLAMA_MODEL"]="local"
        self.fake((200,{"results":[]}),(401,{}),(200,{"message":{"content":"{}"}}))
        self.assertEqual(len(self.submit()["report"]["errors"]),2)
    def test_unsupported_evidence(self):
        answer=dict(hypothesis="h",evidence="invented",alternative="a",checks="c",recommendation="r",sources=[])
        self.fake((200,{"results":[]}),(200,{"choices":[{"message":{"content":json.dumps(answer)}}]}))
        self.assertEqual(self.submit()["report"]["provider"],"offline")
    def test_slack_metadata(self):
        os.environ["SLACK_WEBHOOK"]="https://hooks.slack.com/services/test"
        self.fake((200,{"results":[]}),(401,{}),(200,{}))
        self.submit("critical disk full internal_detail")
        self.assertNotIn("internal_detail",str(self.post.call_args))
    def test_bad_source(self):
        answer=dict(hypothesis="h",evidence="TLS",alternative="a",checks="c",recommendation="r",sources=["unknown"])
        self.fake((200,{"results":[]}),(200,{"choices":[{"message":{"content":json.dumps(answer)}}]}))
        self.assertEqual(self.submit()["report"]["provider"],"offline")
    def test_queue(self):
        import worker
        i=self.client.post("/queue",json={"log":"error"}).json()["id"]
        path="/incidents/"+i+"/review"
        self.assertEqual(self.client.post(path,json={"approve":False}).status_code,409)
        self.assertTrue(worker.once())
        self.assertFalse(worker.once())
        self.assertEqual(self.client.post(path,json={"approve":False}).status_code,200)
        self.assertEqual(len(self.client.get("/audit").json()),2)
    def test_oidc(self):
        import jwt,time
        from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key
        key=generate_private_key(public_exponent=65537,key_size=2048)
        os.environ["OIDC_AUDIENCE"]="desk"
        with patch.object(a,"ISSUER","https://example.org"),patch.object(a,"keys") as k:
            k.return_value.get_signing_key_from_jwt.return_value.key=key.public_key()
            for audience,status in [("desk",200),("other",401)]:
                t=jwt.encode(dict(sub="test",aud=audience,iss=a.ISSUER,exp=int(time.time())+30,iat=int(time.time()),roles=["incident-reader"]),key,algorithm="RS256")
                self.assertEqual(self.client.get("/incidents",headers={"Authorization":"Bearer "+t}).status_code,status)
            self.assertEqual(self.client.get("/incidents").status_code,401)
    def test_health(self):
        self.assertEqual(self.client.get("/health").status_code,200)
    def test_recover(self):
        import worker
        self.client.post("/queue",json={"log":"test"})
        with a.database() as q:
            q("UPDATE jobs SET lease=1,owner='dead'")
        self.assertTrue(worker.once())
    def test_summary_tags(self):
        from tags import suggest
        text="A configuration change during deployment caused cascading failures across cloud services."
        result=self.submit(text)["report"]
        self.assertEqual(result["Experimental summary tags"],suggest(text))
        self.assertTrue(suggest(text))
        self.assertEqual(suggest("zzzzz"),[])
    def test_both_models(self):
        sample=self.client.get('/triage-options').json()['sample']
        data=dict(log='Cannot access the shared network folder',ticket=True,servicenow=sample)
        r=self.client.post('/incidents',json=data).json()['report']
        self.assertEqual(r['Ticket routing · Linear SVM'],'Fileservice')
        self.assertEqual(r['Reassignment · Extra Trees'],'Reassignment predicted')
        self.assertTrue(self.client.post('/incidents',json=data).json()['duplicate'])
        self.assertFalse(self.submit(data['log'])['duplicate'])
        sample['hour']='24'
        self.assertEqual(self.client.post('/incidents',json=data).status_code,422)
    def test_queued_models(self):
        import worker
        data=dict(log='Cannot access the shared network folder',ticket=True,servicenow=self.client.get('/triage-options').json()['sample'])
        self.client.post('/queue',json=data).raise_for_status()
        self.assertTrue(worker.once())
        r=self.client.get('/incidents').json()['items'][0]['report']
        self.assertEqual(r['Ticket routing · Linear SVM'],'Fileservice')
        self.assertIn('Reassignment · Extra Trees',r)
    def test_no_metadata(self):
        r=self.submit()['report']
        self.assertNotIn('Reassignment · Extra Trees',r)
        self.assertNotIn('Ticket routing · Linear SVM',r)
