import os
import sys
import pytest

# Add parent directory to sys.path so we can import modules from the workspace
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from web_app.app import app as flask_app

@pytest.fixture
def app():
    flask_app.config.update({
        "TESTING": True,
    })
    return flask_app

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

@pytest.fixture
def sample_image_path():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'web_app', 'static', 'images', 'sample_construction.jpg'))

@pytest.fixture
def weights_path():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'results', 'OUTPUT', 'weights', 'best.pt'))
