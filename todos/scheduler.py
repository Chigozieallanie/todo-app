from apscheduler.schedulers.background import BackgroundScheduler
from django.utils import timezone
from datetime import timedelta
from .models import Todo
from .email_utils import send_email

def send_deadline_warnings():
    print("Scheduler is running...")
    now = timezone.now()
    in_24_hours = now + timedelta(hours=24)

    upcoming_todos = Todo.objects.filter(
        completed=False,
        deadline__gte=now,
        deadline__lte=in_24_hours
    )

    print(f"Found {upcoming_todos.count()} todos due within 24 hours")

    for todo in upcoming_todos:
        print(f"Sending warning to {todo.user.email} for: {todo.name}")
        send_email(
            to_email=todo.user.email,
            subject="⚠️ Todo Deadline Reminder",
            content=f"""
                <p>Hi {todo.user.username},</p>
                <p>Your todo <strong>"{todo.name}"</strong> is due in less than 24 hours!</p>
                <p>Deadline: {todo.deadline.strftime('%Y-%m-%d %H:%M')}</p>
                <p>Log in to complete it before it's overdue.</p>
            """
        )
        print(f"Email sent to {todo.user.email}")

def start():
    scheduler = BackgroundScheduler()
    scheduler.add_job(send_deadline_warnings, 'interval', hours=24)
    scheduler.start()
    print("Scheduler started!")