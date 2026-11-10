"""The core is carrier-agnostic: Southwest facts come from its pack, and a second pack loads."""

import os
import subprocess
import sys

from stormdesk import config
from stormdesk.carriers import available_packs, load_pack


def test_packs_are_valid():
    assert {"southwest", "template"} <= set(available_packs())
    for key in available_packs():
        assert load_pack(key).validate() == []


def test_config_reads_the_southwest_pack():
    assert config.PACK.key == "southwest"
    assert "MCI" not in config.HANGAR_BASES and "DAL" in config.HANGAR_BASES
    assert config.DIVERSION_CANDIDATES[0] == "STL"
    assert config.POLICIES.um_allowed_international is False
    assert config.COSTS["block_minute_usd"] == 100.76


def test_core_starts_with_another_carrier():
    env = dict(os.environ, STORMDESK_CARRIER="template")
    code = ("from stormdesk import config; from stormdesk.workflow import catalog as C; "
            "assert config.PACK.key == 'template' and C.validate() == []; print(config.PACK.name)")
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                         cwd=str(config.REPO_ROOT), timeout=120)
    assert out.returncode == 0, out.stderr
    assert "Template Air" in out.stdout
