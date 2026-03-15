#!/usr/bin/env python
"""Test script to debug Gemini API connection"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quizgen.settings')
sys.path.insert(0, os.path.dirname(__file__))
django.setup()

from django.conf import settings
import google.generativeai as genai
import json

print("=" * 80)
print("GEMINI API TEST SCRIPT")
print("=" * 80)

# Check API key
api_key = settings.GEMINI_API_KEY
print(f"\n1. API Key Check:")
print(f"   API Key present: {bool(api_key)}")
print(f"   API Key (first 20 chars): {api_key[:20] if api_key else 'MISSING'}...")

# Try to configure
print(f"\n2. Configuring Gemini...")
try:
    genai.configure(api_key=api_key)
    print("   ✓ Configuration successful")
except Exception as e:
    print(f"   ✗ Configuration failed: {e}")
    sys.exit(1)

# Try to get model
print(f"\n3. Loading model...")
try:
    model = genai.GenerativeModel("models/gemini-1.5-flash")
    print("   ✓ Model loaded successfully")
except Exception as e:
    print(f"   ✗ Model loading failed: {e}")
    sys.exit(1)

# Test simple prompt
print(f"\n4. Testing simple API call...")
try:
    response = model.generate_content("Say 'Hello World' in JSON format: {\"message\": \"...\"}")
    print(f"   ✓ API call successful")
    print(f"   Response: {response.text[:100]}...")
except Exception as e:
    print(f"   ✗ API call failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test quiz generation prompt
print(f"\n5. Testing quiz generation...")
test_prompt = """Generate exactly 1 multiple choice quiz question about Python in the Programming category at Medium difficulty level.

CRITICAL REQUIREMENTS:
1. Return ONLY valid JSON (no markdown, no explanations, no extra text)
2. The JSON must be a list of objects
3. Each question object MUST have these exact fields:
   - "text": The question as a string
   - "option1": First option as a string
   - "option2": Second option as a string
   - "option3": Third option as a string
   - "option4": Fourth option as a string
   - "correct_answer": The correct answer as a single letter (A, B, C, or D)

EXAMPLE FORMAT:
[
  {{
    "text": "What is 2 + 2?",
    "option1": "3",
    "option2": "4",
    "option3": "5",
    "option4": "6",
    "correct_answer": "B"
  }}
]

VALID ANSWERS: Only use A, B, C, or D based on the position (option1=A, option2=B, option3=C, option4=D)
NO EXPLANATIONS: Do not include any text before or after the JSON array.
NO MARKDOWN: Do not wrap the JSON in markdown code blocks (no ``` or ```json).
"""

try:
    response = model.generate_content(test_prompt)
    print(f"   ✓ Quiz generation API call successful")
    
    raw_text = response.text.strip()
    print(f"\n   Raw response:")
    print(f"   {raw_text[:200]}...")
    
    # Try to parse JSON
    try:
        questions = json.loads(raw_text)
        print(f"   ✓ JSON parsed successfully")
        print(f"   Number of questions: {len(questions)}")
        if questions:
            q = questions[0]
            print(f"   First question text: {q.get('text', 'MISSING')[:50]}...")
            print(f"   Options: {q.get('option1', 'MISSING')[:20]}...")
    except json.JSONDecodeError as e:
        print(f"   ✗ JSON parsing failed: {e}")
        print(f"   Attempting to extract JSON...")
        
        # Try to extract JSON from markdown
        if raw_text.startswith("```"):
            start_idx = raw_text.find("```") + 3
            start_idx = raw_text.find("\n", start_idx)
            if start_idx != -1:
                start_idx += 1
            else:
                start_idx = 3
            
            end_idx = raw_text.rfind("```")
            if end_idx > start_idx:
                clean_text = raw_text[start_idx:end_idx].strip()
                print(f"   Extracted: {clean_text[:100]}...")
                
                try:
                    questions = json.loads(clean_text)
                    print(f"   ✓ Extracted JSON parsed successfully")
                except json.JSONDecodeError as e2:
                    print(f"   ✗ Still failed: {e2}")
        
except Exception as e:
    print(f"   ✗ Quiz generation failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("TEST COMPLETE")
print("=" * 80)
