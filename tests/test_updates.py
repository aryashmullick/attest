from attest.checks.updates import AUTO_UPGRADES_FILE, check_upd_01
from attest.snapshot import get_apt_config, load_snapshot


def snapshot_with_auto_upgrades(content):
    return {"files": {AUTO_UPGRADES_FILE: {"status": "ok", "content": content}}}


def upd_01_status(snapshot):
    return check_upd_01(get_apt_config(snapshot, AUTO_UPGRADES_FILE))["status"]


ENABLED = 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n'
DISABLED = 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "0";\n'


# ---------- get_apt_config: removes apt's quotes and semicolons ----------

def test_apt_values_lose_their_quotes_and_semicolon():
    config = get_apt_config(snapshot_with_auto_upgrades(ENABLED), AUTO_UPGRADES_FILE)
    assert config == {"APT::Periodic::Update-Package-Lists": "1", "APT::Periodic::Unattended-Upgrade": "1"}


def test_apt_file_not_found_gives_empty_settings():
    snapshot = {"files": {AUTO_UPGRADES_FILE: {"status": "not found"}}}
    assert get_apt_config(snapshot, AUTO_UPGRADES_FILE) == {}


def test_apt_file_unreadable_gives_none():
    snapshot = {"files": {AUTO_UPGRADES_FILE: {"status": "permission denied"}}}
    assert get_apt_config(snapshot, AUTO_UPGRADES_FILE) is None


# ---------- UPD-01: automatic security updates on ----------

def test_unattended_upgrades_enabled_passes():
    assert upd_01_status(snapshot_with_auto_upgrades(ENABLED)) == "pass"


def test_unattended_upgrades_disabled_fails():
    assert upd_01_status(snapshot_with_auto_upgrades(DISABLED)) == "fail"


def test_only_package_list_updates_is_not_enough():
    content = 'APT::Periodic::Update-Package-Lists "1";\n'
    assert upd_01_status(snapshot_with_auto_upgrades(content)) == "fail"


def test_commented_out_enable_line_does_not_count():
    content = '// APT::Periodic::Unattended-Upgrade "1";\n# APT::Periodic::Unattended-Upgrade "1";\n'
    assert upd_01_status(snapshot_with_auto_upgrades(content)) == "fail"


def test_auto_upgrades_file_not_found_fails():
    snapshot = {"files": {AUTO_UPGRADES_FILE: {"status": "not found"}}}
    assert upd_01_status(snapshot) == "fail"


def test_auto_upgrades_file_unreadable_is_an_error():
    snapshot = {"files": {AUTO_UPGRADES_FILE: {"status": "permission denied"}}}
    result = check_upd_01(get_apt_config(snapshot, AUTO_UPGRADES_FILE))
    assert (result["id"], result["status"]) == ("UPD-01", "error")


# ---------- The sample files ----------

def test_weak_sample_fails_upd_01():
    assert upd_01_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_upd_01():
    assert upd_01_status(load_snapshot("samples/hardened.json")) == "pass"
