from django.db import models
from datetime import date

from web_users.models import User, Car


class Policy(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="policies",
        verbose_name="Владелец",
    )
    car = models.ForeignKey(
        Car,
        on_delete=models.PROTECT,
        related_name="policies",
        verbose_name="Автомобиль",
    )
    company = models.CharField(max_length=200, verbose_name="Страховая компания")
    policy_type = models.CharField(max_length=100, verbose_name="Тип полиса")
    start_date = models.DateField(verbose_name="Дата начала")
    end_date = models.DateField(verbose_name="Дата окончания")
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Стоимость",
    )
    is_cancelled = models.BooleanField(
        default=False,
        verbose_name="Полис отменён",
    )

    class Meta:
        ordering = ["end_date"]
        verbose_name = "Страховой полис"
        verbose_name_plural = "Страховые полисы"
        permissions = [
            ("cancel_any_policy", "Может отменять любые страховые полисы"),
        ]

    def get_status(self, today=None):
        if self.is_cancelled:
            return "отменён"
        today = today or date.today()
        if self.end_date < today:
            return "истёк"
        if (self.end_date - today).days <= 30:
            return "истекает"
        return "активен"

    @property
    def status(self):
        return self.get_status()

    def __str__(self):
        return f"Полис №{self.pk} — {self.company}"
