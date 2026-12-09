"""Idempotent local staff view. Executed by the official Django image."""
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission

reader, _ = get_user_model().objects.get_or_create(username="demolezer")
reader.is_staff = True
reader.is_superuser = False
if not reader.check_password(os.environ["READER_PASSWORD"]):
    reader.set_password(os.environ["READER_PASSWORD"])
reader.save()
reader.groups.clear()
reader.user_permissions.set([Permission.objects.get(content_type__app_label="signals",
                                                    content_type__model="signal",
                                                    codename="view_signal")])
