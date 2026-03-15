import google.generativeai as genai
from django.conf import settings
from myapp.models import AIGenerationLog, Category, SubCategory
import json


class GeminiQuizGenerator:

    def __init__(self):
        try:
            api_key = settings.GEMINI_API_KEY
            if not api_key:
                raise ValueError("GEMINI_API_KEY is not set in settings")
            
            print("\n" + "="*80)
            print("🔧 INITIALIZING GEMINI API")
            print("="*80)
            print(f"API Key present: {bool(api_key)}")
            print(f"API Key (first 20 chars): {api_key[:20]}...")
            print("Configuring genai...")
            
            genai.configure(api_key=api_key)
            
            # Try different models in order of preference
            models_to_try = [
                "models/gemini-2.5-flash",
                "models/gemini-2.0-flash",
                "models/gemini-pro-latest",
                "models/gemini-flash-latest",
            ]
            
            self.model = None
            for model_name in models_to_try:
                try:
                    print(f"Trying model: {model_name}...")
                    self.model = genai.GenerativeModel(model_name)
                    # Test if model works with a simple call
                    test_response = self.model.generate_content("test")
                    if test_response:
                        print(f"✅ Using model: {model_name}")
                        break
                except Exception as e:
                    print(f"❌ Model {model_name} not available: {e}")
                    continue
            
            if not self.model:
                raise ValueError("No available Gemini models found")
            
            print("✅ Gemini API initialized successfully")
            print("="*80 + "\n")
        except Exception as e:
            print("\n" + "="*80)
            print("❌ GEMINI INITIALIZATION ERROR")
            print("="*80)
            print(f"Error Type: {type(e).__name__}")
            print(f"Error Message: {e}")
            print(f"Please check your GEMINI_API_KEY in settings.py")
            print("="*80 + "\n")
            raise

    def generate_text_response(self, prompt):
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error in Gemini text generation: {e}")
            return "Error generating response."

    def generate_quiz_questions(self, category, subcategory, difficulty, num_questions=10, user=None):

        prompt = self._build_prompt(category, subcategory, difficulty, num_questions)

        print("\n" + "="*80)
        print("📝 GENERATING QUIZ QUESTIONS")
        print("="*80)
        print(f"Category: {category}")
        print(f"Subcategory: {subcategory}")
        print(f"Difficulty: {difficulty}")
        print(f"Number of questions: {num_questions}")
        print("="*80)

        try:
            print("\n📡 Calling Gemini API...")
            response = self.model.generate_content(prompt)
            print("✅ API response received")

            print("\n" + "-"*80)
            print("=== GEMINI RAW RESPONSE ===")
            print("-"*80)
            print(response.text)
            print("-"*80)

            # ⭐ CLEAN JSON RESPONSE (IMPROVED PARSING)
            clean_text = response.text.strip()

            # Remove markdown code blocks if present
            if clean_text.startswith("```"):
                print("\n🔍 Detected markdown code block, extracting JSON...")
                # Find the opening and closing backticks
                start_idx = clean_text.find("```") + 3
                # Remove language identifier (e.g., "json")
                start_idx = clean_text.find("\n", start_idx)
                if start_idx != -1:
                    start_idx += 1
                else:
                    start_idx = clean_text.find("```") + 3
                
                end_idx = clean_text.rfind("```")
                if end_idx > start_idx:
                    clean_text = clean_text[start_idx:end_idx].strip()
                    print("✅ JSON extracted from markdown")
            
            print("\n" + "-"*80)
            print("=== CLEANED TEXT (READY FOR PARSING) ===")
            print("-"*80)
            print(clean_text[:500])
            if len(clean_text) > 500:
                print(f"... ({len(clean_text)} total characters)")
            print("-"*80)

            print("\n🔄 Parsing JSON...")
            questions = json.loads(clean_text)
            print(f"✅ JSON parsed successfully: {len(questions) if isinstance(questions, list) else 'not a list'} items")

            # Validate that questions have the required fields
            if questions and isinstance(questions, list):
                print(f"\n🔍 Validating {len(questions)} questions...")
                for i, q in enumerate(questions):
                    required_fields = ['text', 'option1', 'option2', 'option3', 'option4', 'correct_answer']
                    missing = [f for f in required_fields if f not in q]
                    if missing:
                        raise ValueError(f"Question {i+1} missing fields: {missing}")
                    if q.get('correct_answer') not in ['A', 'B', 'C', 'D']:
                        raise ValueError(f"Question {i+1} has invalid correct_answer: {q.get('correct_answer')}")
                
                print("✅ All questions validated successfully")
                
                self._log_generation(category, subcategory, difficulty, num_questions, user, prompt)
                print("\n" + "="*80)
                print(f"✅ QUIZ GENERATION SUCCESSFUL: {len(questions)} questions")
                print("="*80 + "\n")
                return questions
            else:
                raise ValueError("Invalid question format received")

        except json.JSONDecodeError as e:
            print("\n" + "="*80)
            print("❌ JSON PARSING ERROR")
            print("="*80)
            print(f"Error: {e}")
            print(f"Could not parse: {clean_text[:200]}")
            print("="*80 + "\n")
        except Exception as e:
            print("\n" + "="*80)
            print("❌ GEMINI API ERROR")
            print("="*80)
            print(f"Error Type: {type(e).__name__}")
            print(f"Error Message: {e}")
            print("="*80)
            import traceback
            traceback.print_exc()
            print("="*80 + "\n")

        # fallback if Gemini fails
        print("\n" + "⚠️ "*40)
        print(f"⚠️  USING FALLBACK QUESTIONS FOR: {category}/{subcategory}")
        print("⚠️ "*40 + "\n")
        return self._generate_fallback_questions(num_questions, category, subcategory, difficulty)

    def _build_prompt(self, category, subcategory, difficulty, num_questions):

        return f"""Generate exactly {num_questions} multiple choice quiz questions about {subcategory} in the {category} category at {difficulty} difficulty level.

CRITICAL REQUIREMENTS:
1. Return ONLY valid JSON (no markdown, no explanations, no extra text)
2. The JSON must be a list of objects
3. Each question object MUST have these exact fields:
   - "text": The complete question as a string (INCLUDING ANY CODE BLOCKS)
   - "option1": First option as a string
   - "option2": Second option as a string
   - "option3": Third option as a string
   - "option4": Fourth option as a string
   - "correct_answer": The correct answer as a single letter (A, B, C, or D)

IMPORTANT FOR CODE QUESTIONS:
- If the question involves code (Python, Java, JavaScript, etc.), INCLUDE THE CODE DIRECTLY IN THE "text" FIELD
- Format code using triple backticks: ```python\\ncode here\\n``` or ```java\\ncode here\\n```
- DO NOT say "the following code" without showing the code
- The code MUST be visible in the question text

EXAMPLE FORMAT:
[
  {{
    "text": "What will be the output of this Python code?\\n```python\\nx = [i**2 for i in range(1, 4)]\\nprint(x)\\n```",
    "option1": "[1, 4, 9]",
    "option2": "[0, 1, 4]",
    "option3": "[1, 2, 3]",
    "option4": "[0, 1, 2]",
    "correct_answer": "A"
  }},
  {{
    "text": "What is the output of the following Java code?\\n```java\\nint[] arr = {{1, 2, 3, 4, 5}};\\nSystem.out.println(arr[2]);\\n```",
    "option1": "1",
    "option2": "2",
    "option3": "3",
    "option4": "4",
    "correct_answer": "C"
  }},
  {{
    "text": "What is the capital of France?",
    "option1": "London",
    "option2": "Berlin",
    "option3": "Paris",
    "option4": "Madrid",
    "correct_answer": "C"
  }}
]

VALID ANSWERS: Only use A, B, C, or D based on the position (option1=A, option2=B, option3=C, option4=D)
NO EXPLANATIONS: Do not include any text before or after the JSON array.
NO MARKDOWN: Do not wrap the JSON in markdown code blocks (no ``` or ```json at the start/end).
CODE IN QUESTIONS: Use escape sequences for newlines in code: \\n (not actual newlines)
"""

    def _generate_fallback_questions(self, num_questions, category, subcategory, difficulty):

        questions = []

        for i in range(num_questions):
            questions.append({
                "text": f"{subcategory} question {i+1}",
                "option1": "Option A",
                "option2": "Option B",
                "option3": "Option C",
                "option4": "Option D",
                "correct_answer": "A"
            })

        return questions

    def _log_generation(self, category, subcategory, difficulty, num_questions, user, prompt):

        try:
            cat_obj = Category.objects.filter(name=category).first()
            subcat_obj = SubCategory.objects.filter(name=subcategory, category=cat_obj).first() if cat_obj else None

            AIGenerationLog.objects.create(
                category=cat_obj,
                subcategory=subcat_obj,
                difficulty=difficulty,
                questions_generated=num_questions,
                generated_by=user,
                prompt_used=prompt
            )
        except Exception as e:
            print(f"Error logging generation: {e}")


gemini_generator = GeminiQuizGenerator()
