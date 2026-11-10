import pytest

from stormdesk.data import build_db, loaders, reconcile


@pytest.fixture(scope="session")
def raw():
    return loaders.load_all()


@pytest.fixture(scope="session")
def rec(raw):
    return reconcile.reconcile(raw)


@pytest.fixture(scope="session")
def built():
    return build_db.build()


@pytest.fixture(autouse=True, scope="session")
def _isolated_run_store(tmp_path_factory):
    """Tests write runs to a temporary store, never to data/runs.db."""
    from stormdesk.core import store
    store.RUNS_DB = tmp_path_factory.mktemp("runs") / "runs.db"
    yield
