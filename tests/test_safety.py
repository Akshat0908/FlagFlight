import asyncio
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

spec=importlib.util.spec_from_file_location('flagflight_app',Path(__file__).resolve().parents[1]/'app.py')
app=importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

@pytest.fixture
def client(monkeypatch):
    app.plans.clear()
    monkeypatch.setattr(app,'settings',lambda:('envkey','secret','free-key'))
    state={'id':7,'name':'checkout','enabled':False}
    async def flags(): return [state.copy()]
    async def propose(*_): return app.Proposal(feature_state_id=7,enabled=True,reason='Enable requested feature.')
    async def update(method,path,body=None):
        assert method=='PATCH' and path=='7/'
        state['enabled']=body['enabled']
        return state.copy()
    monkeypatch.setattr(app,'list_flags',flags)
    monkeypatch.setattr(app,'make_proposal',propose)
    monkeypatch.setattr(app,'flagsmith',update)
    return TestClient(app.app),state

def test_plan_requires_human_approval_and_is_single_use(client):
    http,state=client
    token=http.get('/api/session').json()['token']
    header={'X-Session':token}
    plan=http.post('/api/plan',headers=header,json={'request':'enable checkout'}).json()
    assert state['enabled'] is False
    assert http.post('/api/apply',headers=header,json={'plan_id':plan['plan_id'],'confirm':'wrong'}).status_code==400
    assert state['enabled'] is False
    response=http.post('/api/apply',headers=header,json={'plan_id':plan['plan_id'],'confirm':'checkout ON'})
    assert response.status_code==200 and response.json()['status']=='verified'
    assert http.post('/api/apply',headers=header,json={'plan_id':plan['plan_id'],'confirm':'checkout ON'}).status_code==409

def test_stale_plan_is_rejected(client):
    http,state=client
    header={'X-Session':http.get('/api/session').json()['token']}
    plan=http.post('/api/plan',headers=header,json={'request':'enable checkout'}).json()
    state['enabled']=True
    assert http.post('/api/apply',headers=header,json={'plan_id':plan['plan_id'],'confirm':'checkout ON'}).status_code==409

def test_session_and_origin_required(client):
    http,_=client
    assert http.get('/api/flags').status_code==403
    assert http.get('/api/session',headers={'Origin':'https://evil.example'}).status_code==403

def test_model_cannot_select_unknown_flag(client,monkeypatch):
    http,_=client
    async def invalid(*_): return app.Proposal(feature_state_id=999,enabled=True,reason='invented')
    monkeypatch.setattr(app,'make_proposal',invalid)
    header={'X-Session':http.get('/api/session').json()['token']}
    assert http.post('/api/plan',headers=header,json={'request':'enable checkout'}).status_code==422

def test_paginated_inventory_fails_closed(monkeypatch):
    async def response(*_): return {'results':[], 'next':'https://example.invalid'}
    monkeypatch.setattr(app,'flagsmith',response)
    with pytest.raises(Exception,match='pagination'):
        asyncio.run(app.list_flags())

def test_numeric_feature_ids_are_resolved_and_missing_names_fail_closed(monkeypatch):
    async def states(*_): return {'results':[{'id':7,'feature':45,'enabled':True,'feature_segment':None,'identity':None}], 'next':None}
    async def names(): return {45:'checkout_test'}
    monkeypatch.setattr(app,'flagsmith',states)
    monkeypatch.setattr(app,'sdk_feature_names',names)
    assert asyncio.run(app.list_flags())==[{'id':7,'name':'checkout_test','enabled':True}]
    async def missing(): return {}
    monkeypatch.setattr(app,'sdk_feature_names',missing)
    with pytest.raises(Exception,match='resolve'):
        asyncio.run(app.list_flags())
