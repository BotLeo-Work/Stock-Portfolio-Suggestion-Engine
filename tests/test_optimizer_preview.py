from decimal import Decimal
import pytest
from portfolio_optimizer import preview
from portfolio_web import PROFILES


@pytest.mark.parametrize('profile', PROFILES)
def test_preview_uses_existing_ui(profile):
    client = preview.create_preview_app().test_client()
    assert client.get('/').status_code == 200
    assert client.get('/static/style.css').status_code == 200
    response = client.post('/suggest', data={'amount':'1000.01', 'profile':profile})
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    for text in ('Interface preview', 'optimizer is connected', 'Synthetic example',
                 'Why this portfolio?', '25% in each', 'If every stock falls 10%',
                 f'{profile} portfolio', '$900.01'):
        assert text in html


@pytest.mark.parametrize('profile', PROFILES)
def test_preview_arithmetic_and_cache(profile, monkeypatch):
    calls = []
    original = preview.suggest_portfolio
    def tracked(analysis, profile):
        calls.append(profile)
        return original(analysis, profile)
    monkeypatch.setattr(preview, 'suggest_portfolio', tracked)
    builder = preview.make_preview_builder()
    for amount in ('0.01', '7.03', '1000.01', '1000000000000'):
        result = builder(Decimal(amount), profile)
        h = result['holdings']
        assert len({x['ticker'] for x in h}) == 4
        assert len({x['sector'] for x in h}) >= 3
        assert {x['sector'] for x in h} <= {'Tech', 'Finance', 'Agriculture', 'Health'}
        assert sum(x['allocation'] for x in h) == Decimal(amount)
        assert sum(x['weight'] for x in h) == 1
        assert sum(Decimal(f"{x['weight'] * 100:.2f}") for x in h) == 100
        assert result['portfolio_return'] == sum(x['raw_weight'] * x['historical_return'] for x in h)
        assert result['equal_weight_return'] == sum(x['historical_return'] for x in h) / 4
        assert result['final_value'] == Decimal(amount) * (1 + result['portfolio_return'])
        assert result['decline_loss'] == Decimal(amount) * Decimal('.10')
        assert result['decline_remaining'] == Decimal(amount) * Decimal('.90')
    assert calls == [profile]


@pytest.mark.parametrize('amount', [Decimal('NaN'), Decimal('Infinity'), Decimal('0'), Decimal('-1'), Decimal('1.001'), Decimal('1000000000001'), '1'])
def test_builder_rejects_invalid_amount(amount):
    with pytest.raises(ValueError):
        preview.make_preview_builder()(amount, 'Growth')


def test_preview_failure_returns_503(monkeypatch):
    def fail(*args):
        raise preview.OptimizationError('private details')
    monkeypatch.setattr(preview, 'suggest_portfolio', fail)
    response = preview.create_preview_app().test_client().post('/suggest', data={'amount':'1000', 'profile':'Growth'})
    assert response.status_code == 503
    assert b'private details' not in response.data


def test_rounding_ties_follow_ticker_order():
    assert preview._distribute(1, [Decimal('.25')]*4, ['D','C','B','A']) == [0,0,0,1]
