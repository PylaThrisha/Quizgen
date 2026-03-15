from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash,get_user_model
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.utils import timezone
from django.http import JsonResponse
import json
from django.contrib.auth.decorators import login_required
from .forms import CustomUserCreationForm, ProfileForm
from .models import Profile, Category, SubCategory, Quiz, Question, QuizHistory, UserAnswer, Achievement, UserAchievement
from myapp.utils.gemini_helper import gemini_generator
from django.db.models import Avg, Max, Count
from datetime import date, timedelta
from django.db.models import Sum
# ---------------- Landing Page ----------------
def landing_view(request):
    return render(request, 'landing.html')

# ---------------- Register ----------------
def register_view(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            authenticated_user = authenticate(
                request,
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password1"]
            )
            if authenticated_user is not None:
                login(request, authenticated_user)
                messages.success(request, "Registration successful!")
                return redirect("home")
            else:
                messages.error(request, "Authentication failed. Please login.")
                return redirect("login")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = CustomUserCreationForm()
    
    return render(request, "register.html", {"form": form})

# ---------------- Login ----------------
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard')
        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

# ---------------- Logout ----------------
@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('login')

# ---------------- Dashboard ----------------
@login_required
def dashboard_view(request):
    # Base queryset for all of the user's completed quizzes
    user = request.user
    history = QuizHistory.objects.filter(user=request.user, completed_at__isnull=False).order_by('-completed_at')
    
    # --- 1. Key Stats Calculation ---
    quizzes_taken = history.count()
    average_score = history.aggregate(avg=Avg('score'))['avg'] or 0
    best_score = history.aggregate(max=Max('score'))['max'] or 0

    # --- 2. Streak Calculation ---
    streak = 0
    if quizzes_taken > 0:
        # THIS LINE IS THE FIX:
        # We must explicitly order the distinct dates themselves.
        unique_dates = list(
            history.values_list('completed_at__date', flat=True)
                   .distinct()
                   .order_by('-completed_at__date')
        )
        
        today = date.today()
        
        # A streak is active if the most recent quiz was today or yesterday
        if unique_dates[0] in [today, today - timedelta(days=1)]:
            streak = 1
            # Loop through the dates to find consecutive days
            for i in range(1, len(unique_dates)):
                if unique_dates[i] == unique_dates[i-1] - timedelta(days=1):
                    streak += 1
                else:
                    # If there's a gap, the streak is broken
                    break
    # --- 8. Achievements Logic (Corrected Version) ---
    unlocked_achievements_ids = UserAchievement.objects.filter(user=user).values_list('achievement_id', flat=True)
    achievements_to_check = Achievement.objects.exclude(id__in=unlocked_achievements_ids)

    for achievement in achievements_to_check:
       unlocked = False
       # --- FIX: Use the database keys (e.g., 'QUIZZES_TAKEN') ---
       if achievement.criteria_type == 'QUIZZES_TAKEN' and quizzes_taken >= achievement.criteria_value:
        unlocked = True
       elif achievement.criteria_type == 'STREAK' and streak >= achievement.criteria_value:
        unlocked = True
       elif achievement.criteria_type == 'HIGH_SCORE' and best_score >= achievement.criteria_value:
        unlocked = True
    
       if unlocked:
        UserAchievement.objects.create(user=user, achievement=achievement)

    recent_achievements = UserAchievement.objects.filter(user=user).select_related('achievement').order_by('-unlocked_at')[:4]
    
    # --- THIS IS THE NEW LOGIC FOR THE PIE CHART ---
    overall_stats = history.aggregate(
        total_correct=Sum('correct_answers'),
        total_attempted=Sum('total_questions')
    )
    total_correct = overall_stats.get('total_correct') or 0
    total_attempted = overall_stats.get('total_attempted') or 0
    total_incorrect = total_attempted - total_correct
    
    # Prepare the data for the pie chart [correct_count, incorrect_count]
    pie_chart_data = [total_correct, total_incorrect]
    
    # ... (rest of the view logic remains the same) ...
    recent_activity = history[:5]
    performance_by_category = history.values('quiz__category__name', 'quiz__category__icon_name').annotate(avg_score=Avg('score')).order_by('-avg_score')
    strongest_category = performance_by_category.first()
    weakest_category = performance_by_category.last()
    history_for_chart = list(history[:10])
    history_for_chart.reverse()
    chart_labels = [h.completed_at.strftime("%b %d") for h in history_for_chart]
    chart_data = [round(h.score, 1) for h in history_for_chart]
    
     # --- 6. NEW: Category Performance (Bar Graph) ---
    category_performance = history.values('quiz__category__name').annotate(avg_score=Avg('score')).order_by('quiz__category__name')
    category_chart_labels = [item['quiz__category__name'] for item in category_performance]
    category_chart_data = [round(item['avg_score'], 1) for item in category_performance]

    # --- 7. NEW: Global Leaderboard ---
    UserModel = get_user_model()
    top_users = UserModel.objects.annotate(average_score=Avg('quiz_histories__score')) \
                            .filter(average_score__isnull=False) \
                            .order_by('-average_score')[:5]
    leaderboard_data = []
    for rank, leader_user in enumerate(top_users, 1):
        leaderboard_data.append({
            'rank': rank,
            'display_name': leader_user.profile.display_name or leader_user.username,
            'avatar_url': leader_user.profile.avatar.url if hasattr(leader_user, 'profile') and leader_user.profile.avatar else '/static/default-avatar.jpeg',
            'average_score': round(leader_user.average_score, 1),
            'is_current_user': leader_user.id == user.id
        })
    
    context = {
        'quizzes_taken': quizzes_taken, 'average_score': average_score, 'best_score': best_score,
        'streak': streak, 'recent_activity': recent_activity, 'strongest_category': strongest_category,
        'weakest_category': weakest_category, 'chart_labels': chart_labels, 'chart_data': chart_data,
        'pie_chart_data': pie_chart_data,'category_chart_labels': category_chart_labels,
        'category_chart_data': category_chart_data,
        'leaderboard_data': leaderboard_data,
        'recent_achievements': recent_achievements,
    }
    return render(request, 'dashboard.html', context)

    # --- 3. Recent Activity ---
    recent_activity = history[:5]

    # --- 4. Strengths & Weaknesses ---
    performance_by_category = history.values('quiz__category__name', 'quiz__category__icon_name').annotate(
        avg_score=Avg('score')
    ).order_by('-avg_score')
    
    strongest_category = performance_by_category.first()
    weakest_category = performance_by_category.last()
    
    # --- 5. Performance Graph Data ---
    # This logic now correctly processes the history in chronological order
    history_for_chart = list(history[:10]) # Get the last 10 quizzes
    history_for_chart.reverse() # Reverse the list to be chronological
    
    chart_labels = [h.completed_at.strftime("%b %d") for h in history_for_chart]
    chart_data = [round(h.score, 1) for h in history_for_chart]
    
    # --- Assemble the context ---
    context = {
        'quizzes_taken': quizzes_taken,
        'average_score': average_score,
        'best_score': best_score,
        'streak': streak,
        'recent_activity': recent_activity,
        'strongest_category': strongest_category,
        'weakest_category': weakest_category,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
    }
    return render(request, 'dashboard.html', context)
# ---------------- Profile ----------------
@login_required
def profile_view(request):
    profile = request.user.profile
    avatar_url = profile.avatar.url if profile.avatar else '/static/default-avatar.jpeg'
    return render(request, 'profile.html', {'profile': profile, 'avatar_url': avatar_url})

# ---------------- Edit Profile ----------------
@login_required
def edit_profile(request):
    profile = request.user.profile

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        password_form = PasswordChangeForm(user=request.user, data=request.POST)
        change_password_flag = request.POST.get('change_password') == 'true'

        profile_updated = False
        password_updated = False

        # ✅ Check if the profile form is valid
        if form.is_valid():
            # ✅ Handle avatar clearing
            if request.POST.get('clear_avatar') == 'true':
                if profile.avatar:
                    profile.avatar.delete(save=False)  # Deletes the file from disk
                profile.avatar = None
                profile.save()
                messages.success(request, "Avatar cleared successfully.")
            else:
                form.save()
                messages.success(request, "Profile updated successfully.")
            profile_updated = True

        # ✅ Handle password change
        if change_password_flag:
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                password_updated = True
                messages.success(request, "Your password was successfully updated!")
            else:
                for field, errors in password_form.errors.items():
                    for error in errors:
                        messages.error(request, f"Password Error: {error}")

        # ✅ Redirect to profile page to reflect changes
        return redirect('profile')

    else:
        # For GET requests, initialize form with current profile data
        form = ProfileForm(instance=profile)
        password_form = PasswordChangeForm(user=request.user)

    # ✅ Always fetch the latest profile data before rendering the template
    avatar_url = profile.avatar.url if profile.avatar else '/static/default-avatar.jpeg'

    return render(request, 'edit_profile.html', {
        'form': form,
        'avatar_url': avatar_url,
        'password_form': password_form
    })
    form.save()
# ---------------- Quiz Selection ----------------
@login_required
def quiz_selection_view(request):
    categories = Category.objects.prefetch_related('subcategories').all()
    return render(request, 'quiz_selection.html', {'categories': categories})

# ---------------- Get Subcategories ----------------
@login_required
def get_subcategories(request, category_id):
    subcategories = SubCategory.objects.filter(category_id=category_id).values('id', 'name')
    return JsonResponse(list(subcategories), safe=False)

# ---------------- Generate Quiz ----------------
@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
class GenerateQuizView(View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            category_id = data.get('category_id')
            subcategory_id = data.get('subcategory_id')
            difficulty = data.get('difficulty', 'M')
            num_questions = data.get('num_questions', 10)
            
            category = get_object_or_404(Category, id=category_id)
            subcategory = get_object_or_404(SubCategory, id=subcategory_id)
            
            questions_data = gemini_generator.generate_quiz_questions(
                category.name,
                subcategory.name,
                difficulty,
                num_questions,
                request.user
            )
            
            if not questions_data:
                return JsonResponse({'error': 'Failed to generate questions'}, status=500)
            
            quiz = Quiz.objects.create(
                title=f"AI Generated Quiz - {subcategory.name}",
                description=f"Automatically generated quiz about {subcategory.name}",
                category=category,
                subcategory=subcategory,
                difficulty=difficulty,
                time_limit_minutes=num_questions,
                is_ai_generated=True
            )
            
            print(f"=== SAVING {len(questions_data)} QUESTIONS TO DATABASE ===")
            saved_count = 0
            for i, q_data in enumerate(questions_data):
                print(f"Processing question {i+1}:")
                print(f"  Text: {q_data.get('text', 'MISSING')}")
                print(f"  Option1: '{q_data.get('option1', 'MISSING')}'")
                print(f"  Option2: '{q_data.get('option2', 'MISSING')}'")
                print(f"  Option3: '{q_data.get('option3', 'MISSING')}'")
                print(f"  Option4: '{q_data.get('option4', 'MISSING')}'")
                print(f"  Correct Answer: '{q_data.get('correct_answer', 'MISSING')}'")
                
                # Validate all required fields are present and non-empty
                required_fields = ['text', 'option1', 'option2', 'option3', 'option4', 'correct_answer']
                missing_fields = [field for field in required_fields if not q_data.get(field)]
                
                if missing_fields:
                    print(f"  ERROR: Question {i+1} has missing fields: {missing_fields}")
                    continue
                
                # Validate correct_answer is valid
                if q_data.get('correct_answer') not in ['A', 'B', 'C', 'D']:
                    print(f"  ERROR: Invalid correct_answer '{q_data.get('correct_answer')}'. Must be A, B, C, or D")
                    q_data['correct_answer'] = 'A'  # Default to A if invalid
                
                question = Question.objects.create(
                    quiz=quiz,
                    text=q_data['text'],
                    option1=q_data['option1'],
                    option2=q_data['option2'],
                    option3=q_data['option3'],
                    option4=q_data['option4'],
                    correct_answer=q_data['correct_answer'],
                    difficulty=difficulty,
                    is_ai_generated=True
                )
                
                saved_count += 1
                print(f"  ✓ Saved with ID {question.id}")
                print(f"  Database values after save:")
                print(f"    Text: {question.text[:80]}...")
                print(f"    Option1: '{question.option1}'")
                print(f"    Option2: '{question.option2}'")
                print(f"    Option3: '{question.option3}'")
                print(f"    Option4: '{question.option4}'")
                print(f"    Correct Answer: '{question.correct_answer}'")
                print("-----")
            
            print(f"\n=== SUCCESSFULLY SAVED {saved_count}/{len(questions_data)} QUESTIONS ===\n")
            
            return JsonResponse({
                'success': True,
                'quiz_id': quiz.id,
                'message': f'Generated {len(questions_data)} questions'
            })
            
        except Exception as e:
            print(f"ERROR in GenerateQuizView: {e}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': str(e)}, status=500)

# ---------------- Get Next Question ----------------
@login_required
def get_next_question(request, quiz_history_id):
    quiz_history = get_object_or_404(QuizHistory, id=quiz_history_id, user=request.user)
    answered_ids = quiz_history.user_answers.values_list('question_id', flat=True)
    next_question = quiz_history.quiz.questions.exclude(id__in=answered_ids).first()
    
    if not next_question:
        return JsonResponse({'completed': True})
    
    question_data = {
        'id': next_question.id,
        'text': next_question.text,
        'options': {
            'A': next_question.option1,
            'B': next_question.option2,
            'C': next_question.option3,
            'D': next_question.option4
        }
    }
    
    return JsonResponse(question_data)


# ---------------- Take Quiz ----------------
@login_required
def take_quiz_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions_queryset = quiz.questions.all()
    
    print(f"=== LOADING QUIZ {quiz_id} ===")
    print(f"Number of questions: {questions_queryset.count()}")
    
    if not questions_queryset.exists():
        messages.error(request, "This quiz has no questions.")
        return redirect('quiz_selection')
    
    quiz_history = QuizHistory.objects.create(
        user=request.user,
        quiz=quiz,
        total_questions=questions_queryset.count(),
        selected_difficulty=quiz.difficulty,
        started_at=timezone.now()
    )
    
    questions_list = list(questions_queryset)
    
    for q in questions_list:
        print(f"Question from DB - ID: {q.id}")
        print(f"  Text: {q.text}")
        print(f"  Option1: '{q.option1}'")
        print(f"  Option2: '{q.option2}'")
        print(f"  Option3: '{q.option3}'")
        print(f"  Option4: '{q.option4}'")
        print(f"  Correct Answer: '{q.correct_answer}'")
        print("-----")
    
    print(f"=== PREPARED {len(questions_list)} QUESTIONS FOR TEMPLATE ===")
    print(f"Number of questions: {questions_queryset.count()}")
    return render(request, 'take_quiz.html', {
        'quiz': quiz,
        'quiz_history_id': quiz_history.id,
        'time_limit': quiz.time_limit_minutes * 60,
        'questions': questions_list
    })
   

# ---------------- Submit Quiz ----------------
@csrf_exempt
@login_required
def submit_quiz_view(request):
    if request.method == 'POST':
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = {
                    'quiz_history_id': request.POST.get('quiz_history_id'),
                    'answers': request.POST.get('answers'),
                    'time_taken': request.POST.get('time_taken')
                }

            answers = data.get('answers', {})
            if isinstance(answers, str):
                answers = json.loads(answers)

            quiz_history_id = data.get('quiz_history_id')
            time_taken = data.get('time_taken', 0)

            quiz_history = get_object_or_404(QuizHistory, id=quiz_history_id, user=request.user)
            correct_answers = 0

            for question_id, answer_data in answers.items():
                question = get_object_or_404(Question, id=question_id)
                selected_option = answer_data.get('selected_option')
                is_correct = selected_option == question.correct_answer
                if is_correct:
                    correct_answers += 1
                UserAnswer.objects.create(
                    history=quiz_history,
                    question=question,
                    selected_option=selected_option,
                    is_correct=is_correct,
                    time_taken=answer_data.get('time_taken', 0)
                )

            quiz_history.correct_answers = correct_answers
            quiz_history.score = (correct_answers / quiz_history.total_questions) * 100 if quiz_history.total_questions > 0 else 0
            quiz_history.completed_at = timezone.now()
            quiz_history.save()

            return redirect('quiz_results', quiz_history_id=quiz_history.id)

        except Exception as e:
            print("Error in submit_quiz_view:", e)
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'error': 'Invalid request method'}, status=400)
# ---------------- Quiz Results ----------------
@login_required
def quiz_results_view(request, quiz_history_id):
    quiz_history = get_object_or_404(QuizHistory, id=quiz_history_id, user=request.user)
    user_answers = quiz_history.user_answers.select_related('question')
    
    return render(request, 'quiz_results.html', {
        'quiz_history': quiz_history,
        'user_answers': user_answers
    })

# ---------------- Quiz History ----------------
@login_required
def quiz_history_view(request):
    quiz_histories = QuizHistory.objects.filter(user=request.user).select_related('quiz').order_by('-created_at')
    return render(request, 'quiz_history.html', {'quiz_histories': quiz_histories})

# ---------------- Home ----------------
@login_required
def home_view(request):
    return render(request, 'home.html')

@login_required
def delete_single_history_view(request, history_id):
    if request.method == 'POST':
        # Security check: ensure the history item belongs to the logged-in user
        history_item = get_object_or_404(QuizHistory, id=history_id, user=request.user)
        history_item.delete()
        return JsonResponse({'success': True, 'message': 'Quiz history deleted successfully.'})
    return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=400)

@login_required
def delete_all_history_view(request):
    if request.method == 'POST':
        # Deletes all history items belonging to the logged-in user
        QuizHistory.objects.filter(user=request.user).delete()
        return JsonResponse({'success': True, 'message': 'All quiz history has been deleted.'})
    return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=400)
@login_required
def chatbot_view(request):
    """
    This is the new view that powers the AI chatbot on the dashboard.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_prompt = data.get('prompt')
            history = QuizHistory.objects.filter(user=request.user, completed_at__isnull=False)
            quizzes_taken = history.count()
            user = request.user
            average_score = history.aggregate(avg=Avg('score'))['avg'] or 0
            best_score = history.aggregate(max=Max('score'))['max'] or 0
            # --- Streak Calculation (This was missing) ---
            streak = 0
            if history.exists():
                dates = sorted(list(history.values_list('completed_at__date', flat=True).distinct()), reverse=True)
                today = date.today()
                yesterday = today - timedelta(days=1)
                if dates[0] == today or dates[0] == yesterday:
                    streak = 1
                    last_date = dates[0]
                    for i in range(1, len(dates)):
                        if dates[i] == last_date - timedelta(days=1):
                            streak += 1
                            last_date = dates[i]
                        else:
                            break
            
            # --- Strengths & Weaknesses Calculation (Newly added) ---
            performance_by_category = history.values('quiz__category__name').annotate(
                avg_score=Avg('score')
            ).order_by('-avg_score')
            
            strongest_category = performance_by_category.first()
            weakest_category = performance_by_category.last()

            # Handle cases where user has no history yet
            strongest_cat_name = strongest_category['quiz__category__name'] if strongest_category else 'Not yet determined'
            weakest_cat_name = "Not yet determined"
            if weakest_category and weakest_category != strongest_category:
                weakest_cat_name = weakest_category['quiz__category__name']

            ai_prompt = f"""
            You are a helpful AI performance coach for a quiz application.

            Here is the user's current performance data:
            - Username: {user.username}
            - Display Name: {user.profile.display_name or user.username}
            - Email: {user.email}
            - Quizzes Taken: {quizzes_taken}
            - Average Score: {average_score:.1f}%
            - Best Score: {best_score:.1f}%
            - Current Daily Streak: {streak} days
            - Strongest Category: "{strongest_cat_name}"
            - Weakest Category: "{weakest_cat_name}"

            The user's question is: "{user_prompt}"

            YOUR INSTRUCTIONS:
            1. Analyze the user's question.
            2. If the question is a direct request for a piece of data provided above (like "what is my average score?"), you MUST answer the question directly and state the number first.
            3. After answering directly, you MAY add a short, encouraging, and helpful comment.
            4. Do NOT explain how to calculate things. Use the data you are given.

            EXAMPLE:
            User Question: "what is my average score"
            Correct Answer: "Your current average score is {average_score:.1f}%. Keep up the great work!"
            """
            
            # Get the AI's response using the new prompt
            ai_response = gemini_generator.generate_text_response(ai_prompt)
            return JsonResponse({'success': True, 'response': ai_response})
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method'}, status=400)
            
        