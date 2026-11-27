from django.db import models


class User(models.Model):
    full_name = models.CharField(max_length=200, verbose_name="ФИО")
    phone = models.CharField(max_length=50, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="E-mail")

    class Meta:
        ordering = ["full_name"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.full_name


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
