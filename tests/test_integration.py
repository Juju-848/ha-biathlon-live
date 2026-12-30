"""Intégration et cartes, avec de vraies réponses de l'IBU (22/12/2026)."""

import json
import logging
import pathlib
from unittest.mock import MagicMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
import yaml

from custom_components.biathlon_live.coordinator import fetch_json
from custom_components.biathlon_live.diagnostics import async_get_config_entry_diagnostics
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.helpers.update_coordinator import UpdateFailed

ROOT = pathlib.Path(__file__).parent
S = json.loads((ROOT.parent / "custom_components/biathlon_live/data/saison_2627.json").read_text())
API = "https://biathlonresults.com/modules/sportapi/api"


LEADER = "BTNZL12505200201"
PHOTOS = "https://bthreports.blob.core.windows.net/pub/athletes"


def _register(mock, empty_current=False, photo=f"{PHOTOS}/{LEADER}.png", bio_status=200):
    mock.get(f"{API}/CISBios", params={"IBUId": LEADER}, status=bio_status,
             json={"IBUId": LEADER, "PhotoURI": photo})
    mock.get(f"{API}/Seasons", json=[
        {"SeasonId": "2728", "Description": "2027/2028", "SortOrder": 150, "IsCurrent": False},
        {"SeasonId": "2627", "Description": "2026/2027", "SortOrder": 149, "IsCurrent": True},
        {"SeasonId": "2526", "Description": "2025/2026", "SortOrder": 148, "IsCurrent": False},
    ])
    mock.get(f"{API}/Events", params={"SeasonId": "2627", "Level": 1}, json=S["events"])
    for event_id, races in S["competitions"].items():
        mock.get(f"{API}/Competitions", params={"EventId": event_id}, json=races)
    for cup_id, cup in S["cups"].items():
        old = cup_id.replace("BT2627", "BT2526")
        mock.get(f"{API}/CupResults", params={"CupId": old}, json=cup)
        mock.get(f"{API}/CupResults", params={"CupId": cup_id},
                 json={"Rows": []} if empty_current else cup)


async def _setup(hass, mock, **kw):
    await hass.config.async_set_time_zone("Europe/Paris")
    _register(mock, **kw)
    entry = MockConfigEntry(domain="biathlon_live", title="Biathlon")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _render(hass, name):
    card = yaml.safe_load((ROOT.parent / "dashboard" / name).read_text())
    return Template(card["cards"][0]["content"], hass).async_render(parse_result=False)


async def test_calendar(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    assert entry.state is ConfigEntryState.LOADED

    stage = hass.states.get("sensor.biathlon_prochaine_etape")
    assert stage.state == "Pokljuka" and stage.attributes["manche"] == 4
    assert stage.attributes["pays"] == "Slovénie"
    race = hass.states.get("sensor.biathlon_prochaine_course")
    assert race.state == "2027-01-02T10:25:00+00:00"
    assert race.attributes["course"] == "Sprint hommes"
    left = hass.states.get("sensor.biathlon_etapes_restantes")
    assert left.state == "8" and left.attributes["total_etapes"] == 11
    worlds = next(e for e in left.attributes["calendrier"] if e["type"] == "mondiaux")
    assert worlds["debut"].startswith("2027-02-10") and worlds["fin"].startswith("2027-02-21")

    window = {"start_date_time": "2027-02-01T00:00:00", "end_date_time": "2027-02-28T00:00:00"}
    for cal, count in (("calendar.biathlon_etapes", 1), ("calendar.biathlon_courses", 12)):
        resp = await hass.services.async_call("calendar", "get_events",
            {"entity_id": cal, **window}, blocking=True, return_response=True)
        assert len(resp[cal]["events"]) == count
    stages = await hass.services.async_call("calendar", "get_events",
        {"entity_id": "calendar.biathlon_etapes", **window}, blocking=True, return_response=True)
    ev = stages["calendar.biathlon_etapes"]["events"][0]
    assert (ev["start"], ev["end"]) == ("2027-02-10", "2027-02-22")  # fin exclusive

    out = await _render(hass, "carte_calendrier.yaml")
    print(out)
    assert "Dans 11 jours et 1 h" in out and "**Sprint hommes** | 11:25" in out
    assert "| 🏆 |" in out and "Championnats du monde – Otepää" in out and "10–21 févr." in out


async def test_standings(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    await _setup(hass, aioclient_mock)
    men = hass.states.get("sensor.biathlon_classement_hommes")
    assert men.state == "Campbell Wright" and men.attributes["saison_precedente"] is False
    assert men.attributes["classement"][1]["ecart_leader"] == 26
    assert hass.states.get("sensor.biathlon_classement_femmes").state == "Elvira Oeberg"
    assert hass.states.get("sensor.biathlon_classement_nations_femmes").state == "France"

    out = await _render(hass, "carte_classement.yaml")
    print(out)
    assert "🥇 <b>Campbell Wright</b>" in out and "🥈 <b>Eric Perrot</b>" in out
    for name in ("Emilien Claude", "Quentin Fillon Maillet", "Julia Simon", "Paula Botet"):
        assert name in out
    assert "Sebastian Samuelsson" not in out
    await hass.services.async_call("select", "select_option",
        {"entity_id": "select.biathlon_suivi_hommes_2", "option": "Sebastian Samuelsson"},
        blocking=True)
    out = await _render(hass, "carte_classement.yaml")
    assert out.index("Sebastian Samuelsson") < out.index("Emilien Claude")


async def test_before_first_race(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-10-01T10:00:00+02:00")
    await _setup(hass, aioclient_mock, empty_current=True)
    men = hass.states.get("sensor.biathlon_classement_hommes")
    assert men.attributes["saison"] == "2025/2026" and men.attributes["saison_precedente"]
    assert "classement final 2025/2026" in await _render(hass, "carte_classement.yaml")


async def test_during_and_after(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2027-01-02T12:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    assert entry.runtime_data.update_interval.total_seconds() == 600
    assert "Étape en cours" in await _render(hass, "carte_calendrier.yaml")
    freezer.move_to("2027-04-10T12:00:00+02:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.biathlon_etapes_restantes").state == "0"
    assert "Aucune étape à venir" in await _render(hass, "carte_calendrier.yaml")


async def test_api_down(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(f"{API}/Seasons", status=500)
    entry = MockConfigEntry(domain="biathlon_live")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_config_flow(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    _register(aioclient_mock)
    flow = await hass.config_entries.flow.async_init("biathlon_live", context={"source": "user"})
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert done["type"] == "create_entry" and done["title"] == "Biathlon"


async def test_js_cards(hass: HomeAssistant, aioclient_mock, freezer, hass_client):
    """Les cartes JavaScript sont servies, à la version du manifest, avec les données attendues."""
    freezer.move_to("2026-12-22T10:00:00+01:00")
    await _setup(hass, aioclient_mock)
    folder = ROOT.parent / "custom_components/biathlon_live"
    version = json.loads((folder / "manifest.json").read_text())["version"]
    client = await hass_client()
    resp = await client.get("/biathlon_live/biathlon-live-cards.js")
    assert resp.status == 200 and f'CARDS_VERSION = "{version}"' in await resp.text()

    cal = hass.states.get("sensor.biathlon_etapes_restantes").attributes["calendrier"]
    assert [len(e["courses"]) for e in cal] == [6, 6, 6, 4, 6, 6, 6, 12, 6, 6, 6]
    rows = hass.states.get("sensor.biathlon_classement_hommes").attributes["classement"]
    perrot = next(r for r in rows if r["nom"] == "Eric Perrot")
    assert perrot["prenom"] == "Eric" and perrot["nom_famille"] == "Perrot"
    assert perrot["disciplines"]["SP"] == {"position": 1, "points": 200}


@pytest.mark.parametrize(
    ("kw", "expected"),
    [
        ({}, f"{PHOTOS}/BTFRA12906200101.png"),
        # L'IBU change d'adresse : les photos suivent
        ({"photo": f"https://x/new/{LEADER}.jpg"}, "https://x/new/BTFRA12906200101.jpg"),
        # Fiche indisponible ou sans photo : adresse connue, et le classement reste là
        ({"bio_status": 500}, f"{PHOTOS}/BTFRA12906200101.png"),
        ({"photo": None}, f"{PHOTOS}/BTFRA12906200101.png"),
    ],
)
async def test_photo_url(hass: HomeAssistant, aioclient_mock, freezer, kw, expected):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    await _setup(hass, aioclient_mock, **kw)
    rows = hass.states.get("sensor.biathlon_classement_hommes").attributes["classement"]
    assert next(r for r in rows if r["nom"] == "Eric Perrot")["photo"] == expected


async def test_access_denied(hass: HomeAssistant, aioclient_mock, freezer):
    """Accès refusé (401) sur les données : copie datée, puis retour au direct."""
    freezer.move_to("2026-12-28T19:00:00+01:00")
    await hass.config.async_set_time_zone("Europe/Paris")
    aioclient_mock.get(f"{API}/Seasons", json=[S["saison"]])
    aioclient_mock.get(f"{API}/Events", status=401)
    entry = MockConfigEntry(domain="biathlon_live")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    men = hass.states.get("sensor.biathlon_classement_hommes")
    assert men.state == "Campbell Wright" and men.attributes["donnees_du"] == "2026-12-22"
    assert hass.states.get("sensor.biathlon_prochaine_etape").state == "Pokljuka"

    aioclient_mock.clear_requests()
    _register(aioclient_mock)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    men = hass.states.get("sensor.biathlon_classement_hommes")
    assert men.state == "Campbell Wright" and men.attributes["donnees_du"] is None


KEY = "cle-de-test-0000"


def _all_calls_carry_key(mock, key):
    calls = mock.mock_calls
    return bool(calls) and all((c[3] or {}).get("apikey") == key for c in calls)


async def test_key_setup(hass: HomeAssistant, aioclient_mock, freezer, caplog):
    """Clé saisie à l'ajout : envoyée dans l'en-tête, absente partout ailleurs."""
    caplog.set_level(logging.DEBUG)
    freezer.move_to("2026-12-22T10:00:00+01:00")
    _register(aioclient_mock)
    flow = await hass.config_entries.flow.async_init("biathlon_live", context={"source": "user"})
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {"api_key": f" {KEY} "})
    await hass.async_block_till_done()
    assert done["type"] == "create_entry" and done["data"] == {"api_key": KEY}
    assert _all_calls_carry_key(aioclient_mock, KEY)
    assert not any(KEY in str(c[1]) for c in aioclient_mock.mock_calls)

    entry = done["result"]
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry"] == {"api_key": "**REDACTED**"} and diag["etapes"] == 11
    assert KEY not in str(diag)
    assert KEY not in str([s.as_dict() for s in hass.states.async_all()])
    assert KEY not in "".join(r.getMessage() for r in caplog.records
                              if r.name.startswith("custom_components.biathlon_live"))


@pytest.mark.parametrize(("status", "error"), [(401, "invalid_auth"), (500, "cannot_connect")])
async def test_key_rejected(hass: HomeAssistant, aioclient_mock, status, error):
    aioclient_mock.get(f"{API}/Seasons", json=[S["saison"]])
    aioclient_mock.get(f"{API}/Events", status=status)
    flow = await hass.config_entries.flow.async_init("biathlon_live", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"api_key": KEY})
    assert result["type"] == "form" and result["errors"] == {"base": error}
    assert KEY not in str(result["data_schema"].schema)


async def test_key_reconfigure(hass: HomeAssistant, aioclient_mock, freezer):
    """Installation existante sans clé : on l'ajoute, puis on la retire."""
    freezer.move_to("2026-12-22T10:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    assert _all_calls_carry_key(aioclient_mock, None)
    aioclient_mock.mock_calls.clear()
    for user_input, data in (({"api_key": KEY}, {"api_key": KEY}), ({}, {})):
        flow = await entry.start_reconfigure_flow(hass)
        done = await hass.config_entries.flow.async_configure(flow["flow_id"], user_input)
        await hass.async_block_till_done()
        assert done["reason"] == "reconfigure_successful" and entry.data == data
        assert _all_calls_carry_key(aioclient_mock, data.get("api_key"))
        aioclient_mock.mock_calls.clear()


async def test_key_revoked(hass: HomeAssistant, aioclient_mock, freezer, caplog):
    """Clé révoquée : copie datée, demande d'une nouvelle clé, puis retour au direct."""
    freezer.move_to("2026-12-28T19:00:00+01:00")
    aioclient_mock.get(f"{API}/Seasons", json=[S["saison"]])
    aioclient_mock.get(f"{API}/Events", status=401)
    entry = MockConfigEntry(domain="biathlon_live", data={"api_key": "ancienne-cle"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.data.donnees_du == "2026-12-22"
    assert "ancienne-cle" not in caplog.text
    flows = hass.config_entries.flow.async_progress()
    assert [f["step_id"] for f in flows] == ["reauth_confirm"]

    aioclient_mock.clear_requests()
    _register(aioclient_mock)
    done = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], {"api_key": KEY})
    await hass.async_block_till_done()
    assert done["reason"] == "reauth_successful" and entry.data == {"api_key": KEY}
    assert entry.runtime_data.data.donnees_du is None


async def test_no_redirect_with_key():
    """Avec une clé, aucune redirection n'est suivie."""
    session = MagicMock()
    session.get.side_effect = TimeoutError
    for key in (KEY, None):
        with pytest.raises(UpdateFailed):
            await fetch_json(session, "Events", None, key)
        assert session.get.call_args.kwargs["allow_redirects"] is (key is None)
