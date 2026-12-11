from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь системы = клиент страховой компании.

    Наследует AbstractUser: username, password, email,
    first_name, last_name, is_staff, is_active, date_joined и т.д.
    Добавляет предметные поля: full_name, phone.
    """
    full_name = models.CharField(max_length=200, verbose_name="ФИО")
    phone = models.CharField(max_length=50, blank=True, verbose_name="Телефон")

    REQUIRED_FIELDS = ['email', 'full_name']

    class Meta:
        ordering = ["full_name"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.full_name or self.username


class Car(models.Model):
    owner = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="cars",
        verbose_name="Владелец",
    )
    license_plate = models.CharField(max_length=20, verbose_name="Госномер")
    model = models.CharField(max_length=200, blank=True, verbose_name="Модель")

    class Meta:
        ordering = ["license_plate"]
        verbose_name = "Автомобиль"
        verbose_name_plural = "Автомобили"

    def __str__(self):
        return f"{self.license_plate} ({self.model})"
