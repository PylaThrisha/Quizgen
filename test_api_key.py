#!/usr/bin/env python
"""Quick test to verify Gemini API key"""
import os
import sys

api_key = 'AIzaSyCLF8LtcJ1JYkqnqElpWhaVGl_di78iMP8'

print("="*80)
print("GEMINI API KEY TEST")
print("="*80)
print(f"\nAPI Key: {api_key[:30]}...")
print(f"API Key length: {len(api_key)}")

try:
    import google.generativeai as genai
    print("\n✅ google.generativeai imported successfully")
except ImportError as e:
    print(f"\n❌ Failed to import google.generativeai: {e}")
    sys.exit(1)

try:
    print("\n🔐 Configuring API...")
    genai.configure(api_key=api_key)
    print("✅ API configured")
except Exception as e:
    print(f"❌ Configuration failed: {e}")
    sys.exit(1)

try:
    print("\n🤖 Loading model...")
    # Try different models
    models_to_try = ["gemini-pro", "gemini-1.0-pro", "gemini-1.5-pro", "gemini-1.5-flash"]
    model = None
    for model_name in models_to_try:
        try:
            print(f"  Trying {model_name}...", end=" ")
            model = genai.GenerativeModel(model_name)
            test = model.generate_content("test")
            print("✅")
            print(f"✅ Using model: {model_name}")
            break
        except Exception as e:
            print(f"❌")
    
    if not model:
        raise Exception("No models available")
except Exception as e:
    print(f"❌ Model loading failed: {e}")
    sys.exit(1)

try:
    print("\n📝 Testing with a simple prompt...")
    response = model.generate_content("Say hello")
    print(f"✅ API call successful!")
    print(f"Response: {response.text[:100]}")
except Exception as e:
    print(f"❌ API call failed: {e}")
    print(f"Error type: {type(e).__name__}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*80)
print("✅ ALL TESTS PASSED - API IS WORKING")
print("="*80)
