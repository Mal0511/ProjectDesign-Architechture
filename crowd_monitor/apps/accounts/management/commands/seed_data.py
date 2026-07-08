from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from apps.accounts.models import UserProfile
from apps.alerts.models import AlertConfig
from apps.cameras.models import Camera


class Command(BaseCommand):
    help = "Create the initial admin account, alert configuration, and sample cameras."

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={"is_staff": True, "is_superuser": True, "is_active": True},
        )
        if created:
            admin_user.set_password("Admin@1234")
            admin_user.save()
        else:
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.is_active = True
            admin_user.save(update_fields=["is_staff", "is_superuser", "is_active"])

        profile = admin_user.userprofile
        profile.role = UserProfile.ROLE_ADMIN
        profile.is_active = True
        profile.save(update_fields=["role", "is_active"])

        AlertConfig.objects.update_or_create(
            pk=1,
            defaults={
                "low_threshold": 10,
                "medium_threshold": 25,
                "high_threshold": 50,
                "alert_email": "alerts@example.com",
                "alert_cooldown_sec": 300,
                "updated_by": admin_user,
            },
        )

        Camera.objects.get_or_create(
            name="Lobby Webcam",
            defaults={
                "location": "Main lobby",
                "source_type": Camera.SOURCE_WEBCAM,
                "source_url": "0",
                "status": Camera.STATUS_OFFLINE,
            },
        )
        Camera.objects.get_or_create(
            name="Gate RTSP",
            defaults={
                "location": "Entry gate",
                "source_type": Camera.SOURCE_RTSP,
                "source_url": "rtsp://example.com/stream",
                "status": Camera.STATUS_OFFLINE,
            },
        )

        self.stdout.write(self.style.SUCCESS("Seed data ready."))
        self.stdout.write("Login at /accounts/login/ with username admin and password Admin@1234.")
        self.stdout.write("Update alerts@example.com in /alerts/config/ before using email alerts.")
