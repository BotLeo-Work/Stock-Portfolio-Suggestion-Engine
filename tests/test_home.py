from portfolio_web import create_app


def test_home_has_local_scene_and_working_anchor_destinations():
    client = create_app({'TESTING': True}).test_client()
    html = client.get('/').get_data(as_text=True)
    assert 'id="home"' in html
    assert 'href="#workspace"' in html and 'id="workspace"' in html
    assert 'href="#how-it-works"' in html and 'id="how-it-works"' in html
    assert 'sculpture-fallback' in html
    assert 'not a suggested allocation' in html
    for asset in ('home.js','vendor/three-r180/three.module.min.js','vendor/three-r180/three.core.min.js'):
        assert client.get('/static/'+asset).status_code == 200


def test_submit_and_error_keep_hero_above_results():
    client = create_app({'TESTING': True}).test_client()
    for amount, status in [('1000',200),('-1',400)]:
        response = client.post('/suggest',data={'amount':amount,'profile':'Balanced'})
        html = response.get_data(as_text=True)
        assert response.status_code == status
        assert 'id="home"' in html
        assert '/static/home.js' in html
        assert html.index('id="home"') < html.index('id="results"')
        assert 'href="#home"' in html
        assert 'id="results"' in html


def test_selected_holdings_use_table_without_carousel():
    client = create_app({'TESTING': True}).test_client()
    html = client.post('/suggest',data={'amount':'1000','profile':'Balanced'}).get_data(as_text=True)
    assert 'aria-roledescription="carousel"' not in html
    assert 'Play carousel' not in html
    assert '<table>' in html and html.count('<tbody>') == 1
    assert html.count('<th scope="row"><strong>') == 4
    assert client.get('/static/workspace.js').status_code == 200
