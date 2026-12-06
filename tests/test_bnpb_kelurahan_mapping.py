"""BNPB district mapping of kelurahan names (the "BNPB district mapping gap")."""

import pytest

from services.bnpb_context import MAPPING_CONFIDENCE_THRESHOLD, map_to_jakarta_district


@pytest.mark.parametrize("name, kota", [
    # Named after another kecamatan: the substring tier used to send these to that kecamatan's kota.
    ("Menteng Atas", "Jakarta Selatan"),    # Setiabudi, was Jakarta Pusat ("menteng")
    ("Grogol Utara", "Jakarta Selatan"),    # Kebayoran Lama, was Jakarta Barat ("grogol")
    ("Ujung Menteng", "Jakarta Timur"),     # Cakung, was Jakarta Pusat
    # Never mapped before.
    ("Cililitan", "Jakarta Timur"),
    ("Kel. Pinang Ranti", "Jakarta Timur"),
    ("Kampung Melayu", "Jakarta Timur"),
])
def test_kelurahan_map_to_the_kota_of_their_kecamatan(name, kota):
    district, confidence = map_to_jakarta_district(name)
    assert district == kota
    assert confidence >= MAPPING_CONFIDENCE_THRESHOLD


def test_kecamatan_names_keep_their_hand_written_entry():
    assert map_to_jakarta_district("Menteng") == ("Jakarta Pusat", 0.9)
    assert map_to_jakarta_district("Grogol Petamburan")[0] == "Jakarta Barat"


def test_ordinary_word_kelurahan_are_not_found_inside_other_text():
    # "Tengah" is a kelurahan in Kramat Jati, but not in "Jakarta Tengah Kota" style text.
    assert map_to_jakarta_district("Tengah")[0] == "Jakarta Timur"
    assert map_to_jakarta_district("banjir di tengah jalan")[0] is None


@pytest.mark.parametrize("name, kota", [
    # Not in kelurahan_flood_history.json (2020-2025): from the BPBD events 2013-2025, spelling variants included.
    ("Bali Mester", "Jakarta Timur"), ("Balimester", "Jakarta Timur"),
    ("Pengadegan", "Jakarta Selatan"), ("Pangadegan", "Jakarta Selatan"),
    ("Tanah Sereal", "Jakarta Barat"), ("Papango", "Jakarta Utara"), ("Gunung Sa Utara", "Jakarta Pusat"),
])
def test_older_and_misspelt_kelurahan_map_too(name, kota):
    district, confidence = map_to_jakarta_district(name)
    assert district == kota and confidence >= MAPPING_CONFIDENCE_THRESHOLD


def test_history_file_files_each_kelurahan_under_its_kecamatans_kota():
    """BPBD filed whole South Jakarta kecamatan (Tebet, Pancoran, Setiabudi ...) under Jakarta Barat."""
    import json
    from pathlib import Path

    from services.bnpb_context import kota_of_kecamatan

    path = Path(__file__).resolve().parents[1] / "data" / "bundled" / "kelurahan_flood_history.json"
    rows = json.loads(path.read_text(encoding="utf-8"))["kelurahan"]
    wrong = {k: r["kota"] for k, r in rows.items() if kota_of_kecamatan(r["kecamatan"]) not in (None, r["kota"])}
    assert wrong == {}
    assert rows["MENTENG ATAS"]["kota"] == "Jakarta Selatan"
