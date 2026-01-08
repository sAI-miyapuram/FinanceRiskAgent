"""Check local LLM availability."""

import httpx
import json
import asyncio

async def check_models():
    print("🔍 Checking Ollama Availability...")
    
    url = "http://localhost:11434"
    
    # 1. Check Tags (Installed Models)
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{url}/api/tags")
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                print(f"✅ Ollama is running.")
                print(f"📚 Installed Models ({len(models)}):")
                for m in models:
                    size_gb = m.get('size', 0) / (1024**3)
                    print(f"   - {m['name']} ({size_gb:.1f} GB)")
            else:
                print(f"❌ Failed to get models: {resp.status_code}")
                return
            
            # 2. Test Generation
            test_model = "llama3:latest"
            # Use first available model if llama3 not found
            if models:
                 model_names = [m['name'] for m in models]
                 if "llama3:latest" not in model_names:
                     test_model = model_names[0]
            
            print(f"\n🧪 Testing generation with '{test_model}'...")
            
            payload = {
                "model": test_model,
                "prompt": "Say 'System Online' and nothing else.",
                "stream": False
            }
            
            resp = await client.post(f"{url}/api/generate", json=payload, timeout=30.0)
            if resp.status_code == 200:
                print(f"✅ Response received: {resp.json().get('response', '').strip()}")
            else:
                print(f"❌ Generation failed: {resp.text}")

    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("   Is Ollama running? (Start it with 'ollama serve')")

if __name__ == "__main__":
    asyncio.run(check_models())
