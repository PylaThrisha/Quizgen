#!/usr/bin/env python
"""List available Gemini models"""
import os
import sys

api_key = 'AIzaSyCLF8LtcJ1JYkqnqElpWhaVGl_di78iMP8'

print("="*80)
print("LISTING AVAILABLE GEMINI MODELS")
print("="*80)

try:
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    
    print("\n📋 Available models:")
    print("-"*80)
    try:
        models = genai.list_models()
        for model in models:
            print(f"  • {model.name}")
    except Exception as e:
        print(f"Could not list models: {e}")
        print("\nTrying legacy models...")
        
        # Known models that might work
        known_models = [
            "models/gemini-pro",
            "models/gemini-pro-vision",
            "models/text-bison-001",
            "models/chat-bison-001",
        ]
        
        for model in known_models:
            try:
                genai.GenerativeModel(model)
                print(f"  ✅ {model}")
            except:
                print(f"  ❌ {model}")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
