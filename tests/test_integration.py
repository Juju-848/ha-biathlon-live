"""Intégration et cartes, avec une saison fictive au format de l'IBU."""

import json
import pathlib

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
import yaml

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template

from . import samples

ROOT = pathlib.Path(__file__).parent
URL = "https://www.biathlonworld.com/calendar"
HOME = "https://www.biathlonworld.com/"


async def _setup(hass, mock, text=None, home=None):
    await hass.config.async_set_time_zone("Europe/Paris")
    mock.get(URL, text=text or samples.page())
    mock.get(HOME, **(home or {"text": samples.home()}))
    entry = MockConfigEntry(domain="biathlon_live", title="Biathlon")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _refresh(hass, entry):
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


async def _render(hass, name):
    card = yaml.safe_load((ROOT.parent / "dashboard" / name).read_text())
    return Template(card["cards"][0]["content"], hass).async_render(parse_result=False)


def _races(hass):
    cal = hass.states.get("sensor.biathlon_etapes_restantes").attributes["calendrier"]
    return [len(e["courses"]) for e in cal]


async def test_calendar(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    assert entry.state is ConfigEntryState.LOADED

    stage = hass.states.get("sensor.biathlon_prochaine_etape")
    assert stage.state == "Valbrune" and stage.attributes["manche"] == 2
    assert stage.attributes["pays"] == "France"
    assert stage.attributes["attribution"] == "Source: IBU Datacenter"
    race = hass.states.get("sensor.biathlon_prochaine_course")
    assert race.state == "2027-01-02T10:25:00+00:00"
    assert race.attributes["course"] == "Sprint hommes"
    left = hass.states.get("sensor.biathlon_etapes_restantes")
    assert left.state == "3" and left.attributes["total_etapes"] == 4
    assert _races(hass) == [0, 4, 0, 0]
    worlds = next(e for e in left.attributes["calendrier"] if e["type"] == "mondiaux")
    assert worlds["debut"].startswith("2027-02-10") and worlds["fin"].startswith("2027-02-21")

    window = {"start_date_time": "2027-01-01T00:00:00", "end_date_time": "2027-02-28T00:00:00"}
    for cal, count in (("calendar.biathlon_etapes", 2), ("calendar.biathlon_courses", 4)):
        resp = await hass.services.async_call("calendar", "get_events",
            {"entity_id": cal, **window}, blocking=True, return_response=True)
        assert len(resp[cal]["events"]) == count
    stages = await hass.services.async_call("calendar", "get_events",
        {"entity_id": "calendar.biathlon_etapes", **window}, blocking=True, return_response=True)
    ev = stages["calendar.biathlon_etapes"]["events"][1]
    assert (ev["start"], ev["end"]) == ("2027-02-10", "2027-02-22")  # fin exclusive

    out = await _render(hass, "carte_calendrier.yaml")
    assert "Dans 11 jours et 1 h" in out and "**Sprint hommes** | 11:25" in out
    assert "| 🏆 |" in out and "Championnats du monde – Otepää" in out and "10–21 févr." in out


async def test_podiums(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    await _setup(hass, aioclient_mock)
    men = hass.states.get("sensor.biathlon_classement_hommes")
    assert men.state == "Nils Fjellstad" and men.attributes["saison"] == "2026/2027"
    assert men.attributes["saison_precedente"] is False
    rows = men.attributes["classement"]
    assert [(r["position"], r["nom"], r["ecart_leader"]) for r in rows] == [
        (1, "Nils Fjellstad", 0), (2, "Luc Moreau", 26), (3, "Karl Steinbach", 26)]
    assert rows[0]["photo"].endswith("/athletes/BTTESTFJELLSTAD.png")
    assert hass.states.get("sensor.biathlon_classement_femmes").state == "Anna Lindmark"
    assert hass.states.get("sensor.biathlon_classement_nations_hommes").state == "unknown"
    out = await _render(hass, "carte_classement.yaml")
    assert "🥇 <b>Nils Fjellstad</b>" in out and "🥉 <b>Ingrid Solheim</b>" in out


async def test_previous_season(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-10-01T10:00:00+02:00")
    await _setup(hass, aioclient_mock, home={"text": samples.home("2526")})
    men = hass.states.get("sensor.biathlon_classement_hommes")
    assert men.attributes["saison"] == "2025/2026" and men.attributes["saison_precedente"]


@pytest.mark.parametrize("answer", [{"status": 500}, {"text": "<html>refonte</html>"}])
async def test_home_down(hass: HomeAssistant, aioclient_mock, freezer, answer):
    """Sans la page d'accueil, le calendrier marche et le dernier podium est gardé."""
    freezer.move_to("2026-12-22T10:00:00+01:00")
    entry = await _setup(hass, aioclient_mock, home=answer)
    assert hass.states.get("sensor.biathlon_prochaine_etape").state == "Valbrune"
    assert hass.states.get("sensor.biathlon_classement_hommes").state == "unknown"
    for home, day in (({"text": samples.home()}, 23), (answer, 24)):
        aioclient_mock.clear_requests()
        aioclient_mock.get(URL, text=samples.page())
        aioclient_mock.get(HOME, **home)
        freezer.move_to(f"2026-12-{day}T10:00:00+01:00")
        await _refresh(hass, entry)
        assert hass.states.get("sensor.biathlon_classement_hommes").state == "Nils Fjellstad"


async def test_reading_rhythm(hass: HomeAssistant, aioclient_mock, freezer):
    """6 heures, ou après une course ; les horaires déjà vus restent quand la page change d'étape."""
    freezer.move_to("2027-01-02T12:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    assert "Étape en cours" in await _render(hass, "carte_calendrier.yaml")
    assert entry.runtime_data.update_interval.total_seconds() == 300
    # Sprint hommes fini à 12 h 45 : relecture à 13 h 30, une seule fois
    for clock, calls in (("13:25", 2), ("13:31", 4), ("14:00", 4), ("16:20", 6), ("17:00", 6)):
        freezer.move_to(f"2027-01-02T{clock}:00+01:00")
        await _refresh(hass, entry)
        assert aioclient_mock.call_count == calls, clock
    assert hass.states.get("sensor.biathlon_prochaine_course").attributes["course"] == (
        "Mass start hommes")

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, text=samples.page(shown=2))
    aioclient_mock.get(HOME, text=samples.home())
    freezer.move_to("2027-01-02T22:21:00+01:00")
    await _refresh(hass, entry)
    assert aioclient_mock.call_count == 2 and _races(hass) == [0, 4, 5, 0]


@pytest.mark.parametrize("answer", [{"status": 500}, {"text": "<html>refonte</html>"}])
async def test_page_down(hass: HomeAssistant, aioclient_mock, freezer, answer):
    """Page en panne ou modifiée : le calendrier reste, même après un redémarrage."""
    freezer.move_to("2026-12-22T10:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, **answer)
    freezer.move_to("2026-12-23T10:00:00+01:00")
    await _refresh(hass, entry)
    assert hass.states.get("sensor.biathlon_prochaine_etape").state == "Valbrune"
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED and _races(hass) == [0, 4, 0, 0]


@pytest.mark.parametrize("answer", [{"status": 500}, {"text": "<html>refonte</html>"}])
async def test_first_read_fails(hass: HomeAssistant, aioclient_mock, answer):
    aioclient_mock.get(URL, **answer)
    entry = MockConfigEntry(domain="biathlon_live")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_races_of_another_stage(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    await _setup(hass, aioclient_mock, samples.page(shown=1, races_of=3))
    assert _races(hass) == [0, 0, 0, 0]


async def test_last_day_and_end(hass: HomeAssistant, aioclient_mock, freezer):
    """Sans horaires, l'étape dure jusqu'au soir du dernier jour."""
    freezer.move_to("2027-03-21T15:00:00+01:00")
    entry = await _setup(hass, aioclient_mock)
    assert hass.states.get("sensor.biathlon_prochaine_etape").state == "Sonnberg"
    freezer.move_to("2027-04-10T12:00:00+02:00")
    await _refresh(hass, entry)
    assert hass.states.get("sensor.biathlon_etapes_restantes").state == "0"
    assert "Aucune étape à venir" in await _render(hass, "carte_calendrier.yaml")


async def test_config_flow(hass: HomeAssistant, aioclient_mock, freezer, hass_storage):
    freezer.move_to("2026-12-22T10:00:00+01:00")
    aioclient_mock.get(URL, text=samples.page())
    aioclient_mock.get(HOME, text=samples.home())
    flow = await hass.config_entries.flow.async_init("biathlon_live", context={"source": "user"})
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    await hass.async_block_till_done()
    assert done["type"] == "create_entry" and done["title"] == "Biathlon"
    key = f"biathlon_live.{done['result'].entry_id}"
    assert key in hass_storage
    await hass.config_entries.async_remove(done["result"].entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


async def test_js_cards(hass: HomeAssistant, aioclient_mock, freezer, hass_client):
    """Les cartes JavaScript sont servies, à la version du manifest."""
    freezer.move_to("2026-12-22T10:00:00+01:00")
    await _setup(hass, aioclient_mock)
    folder = ROOT.parent / "custom_components/biathlon_live"
    version = json.loads((folder / "manifest.json").read_text())["version"]
    client = await hass_client()
    resp = await client.get("/biathlon_live/biathlon-live-cards.js")
    text = await resp.text()
    assert resp.status == 200 and f'CARDS_VERSION = "{version}"' in text
    assert "Source: IBU Datacenter" in text
