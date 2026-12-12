import json
from unittest.mock import MagicMock

import pytest

from agent import DefaultAgent


def test_agent_instructions():
    agent = DefaultAgent()
    assert "Apex" in agent.instructions
    assert "debt collector" in agent.instructions.lower()


@pytest.mark.asyncio
async def test_save_customer_data(tmp_path, monkeypatch):
    # Change working directory to a temp directory to keep tests clean
    monkeypatch.chdir(tmp_path)

    agent = DefaultAgent()
    mock_ctx = MagicMock()

    res = await agent.save_customer_data(
        ctx=mock_ctx,
        name="Jane Doe",
        phone_number="123-456-7890",
        address="123 Main St, City, Country",
    )

    assert res == "Customer details saved successfully."

    file_path = tmp_path / "customer_data.json"
    assert file_path.exists()

    with open(file_path) as f:
        data = json.load(f)

    assert data["name"] == "Jane Doe"
    assert data["phone_number"] == "123-456-7890"
    assert data["address"] == "123 Main St, City, Country"


def test_agent_tools():
    agent = DefaultAgent()
    tool_names = [t.id for t in agent.tools]
    assert "save_customer_data" in tool_names
    assert "end_call" in tool_names


def test_transcribe_audio_files():
    import os
    import json
    import urllib.request
    from dotenv import load_dotenv

    load_dotenv(".env.local")
    api_key = os.getenv("DEEPGRAM_API_KEY")
    assert api_key is not None

    audio_dir = "scenario"
    files = ["1.opus", "2.opus", "3.opus", "4.opus"]

    for filename in files:
        filepath = os.path.join(audio_dir, filename)
        if not os.path.exists(filepath):
            continue
        print(f"\nTranscribing {filename}...")
        try:
            with open(filepath, 'rb') as audio_file:
                audio_data = audio_file.read()
            
            url = "https://api.deepgram.com/v1/listen?detect_language=true&smart_format=true"
            req = urllib.request.Request(
                url,
                data=audio_data,
                headers={
                    "Authorization": f"Token {api_key}",
                    "Content-Type": "audio/ogg"
                },
                method="POST"
            )
            
            with urllib.request.urlopen(req) as response:
                res_data = response.read()
                result = json.loads(res_data.decode("utf-8"))
                
                transcript = result['results']['channels'][0]['alternatives'][0]['transcript']
                detected_lang = result['results']['channels'][0].get('detected_language', 'unknown')
                print(f"Detected Language: {detected_lang}")
                print(f"Transcript: {transcript}")
                
                output_filepath = os.path.join(audio_dir, filename.replace(".opus", ".txt"))
                with open(output_filepath, "w", encoding="utf-8") as out_f:
                    out_f.write(f"Language: {detected_lang}\n\n{transcript}")
        except Exception as e:
            print(f"Error: {e}")
