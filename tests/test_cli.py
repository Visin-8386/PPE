import os
import sys
import subprocess
import pytest

def test_cli_help():
    """Test that the CLI tool displays a help menu when --help is called."""
    cli_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'test_model.py'))
    result = subprocess.run(
        [sys.executable, cli_path, '--help'],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert 'Test trained YOLO11n PPE model' in result.stdout
    assert '--image' in result.stdout
    assert '--conf' in result.stdout
    assert '--weights' in result.stdout

def test_cli_prediction(sample_image_path, weights_path):
    """Test running prediction via the CLI script actually predicts and outputs details."""
    cli_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'test_model.py'))
    output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'results', 'predictions', 'test_cli_output.jpg'))
    
    # If old output exists, remove it
    if os.path.exists(output_path):
        os.remove(output_path)

    # Run CLI prediction command
    result = subprocess.run(
        [
            sys.executable, cli_path,
            '--image', sample_image_path,
            '--weights', weights_path,
            '--output', output_path,
            '--conf', '0.25'
        ],
        capture_output=True,
        text=True
    )
    
    # Verify execution was successful
    assert result.returncode == 0
    assert 'Loading YOLO11n PPE Model' in result.stdout
    assert 'Saved annotated image to' in result.stdout
    assert 'Detection Summary' in result.stdout
    assert 'Class Counts Summary' in result.stdout
    assert 'Safety Assessment' in result.stdout
    
    # Verify output file was created
    assert os.path.exists(output_path), "The CLI should save the annotated output image"
    assert os.path.getsize(output_path) > 0, "The saved image should not be empty"
    
    # Clean up output file
    if os.path.exists(output_path):
        os.remove(output_path)
