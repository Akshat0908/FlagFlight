import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient

spec=importlib.util.spec_from_file_location('flagflight_demo',Path(__file__).resolve().parents[1]/'app.py')
app=importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

def test_simulation_is_labelled_and_round_trips(monkeypatch):
    monkeypatch.setenv('FLAGFLIGHT_DEMO','true')
    app.DEMO_STATE['enabled']=False
    client=TestClient(app.app)
    session=client.get('/api/session').json()
    assert session['demo'] is True
    headers={'X-Session':session['token']}
    plan=client.post('/api/plan',headers=headers,json={'request':'Enable checkout_test'}).json()
    assert plan['demo'] is True and 'Simulation only' in plan['caveat']
    result=client.post('/api/apply',headers=headers,json={'plan_id':plan['plan_id'],'confirm':'checkout_test ON'}).json()
    assert result['status']=='simulated' and result['flag']['enabled'] is True

def test_incident_containment_never_targets_live_environment(monkeypatch):
    monkeypatch.setenv('FLAGFLIGHT_DEMO','false')
    client=TestClient(app.app)
    headers={'X-Session':client.get('/api/session').json()['token']}
    assert client.get('/api/incident').json()['source']=='synthetic'
    assert client.post('/api/incident/plan',headers=headers).status_code==403

def test_simulated_incident_requires_approval(monkeypatch):
    monkeypatch.setenv('FLAGFLIGHT_DEMO','true')
    app.DEMO_STATE['enabled']=True
    client=TestClient(app.app)
    headers={'X-Session':client.get('/api/session').json()['token']}
    plan=client.post('/api/incident/plan',headers=headers).json()
    assert app.DEMO_STATE['enabled'] is True
    assert plan['approval_phrase']=='checkout_test OFF'
    response=client.post('/api/apply',headers=headers,json={'plan_id':plan['plan_id'],'confirm':'checkout_test OFF'}).json()
    assert response['status']=='simulated' and app.DEMO_STATE['enabled'] is False
