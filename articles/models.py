from django.db import models


class Article(models.Model):
    reference = models.CharField(max_length=50, unique=True)
    designation = models.CharField(max_length=200)
    stock_actuel = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.reference} - {self.designation}"