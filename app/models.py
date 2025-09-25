# expenses/models.py
from django.db import models
import uuid
from decimal import Decimal

class Event(models.Model):
  id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
  title = models.CharField(max_length=200, default="Untitled Event")
  currency = models.CharField(max_length=10, default="NGN")
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name = "Event"
    verbose_name_plural = "Events"
    ordering = ["-created_at", "title"]

  def __str__(self):
    return self.title


class Participant(models.Model):
  event = models.ForeignKey(Event, related_name="participants", on_delete=models.CASCADE)
  name = models.CharField(max_length=120)
  email = models.EmailField(blank=True, null=True)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name = "Participant"
    verbose_name_plural = "Participants"
    ordering = ["name"]

  def __str__(self):
    return self.name


class Expense(models.Model):
  event = models.ForeignKey(Event, related_name="expenses", on_delete=models.CASCADE)
  payer = models.ForeignKey(Participant, related_name="paid_expenses", on_delete=models.CASCADE)
  amount = models.DecimalField(max_digits=12, decimal_places=2)  # use Decimal
  description = models.CharField(max_length=300, blank=True)
  date = models.DateField(auto_now_add=True)

  participants = models.ManyToManyField(
    Participant,
    through='ExpenseShare',
    related_name='expense_participations',
  )

  class Meta:
    verbose_name = "Expense"
    verbose_name_plural = "Expenses"
    ordering = ["-date", "description"]

  def __str__(self):
    return f"{self.description} ({self.amount})"


class ExpenseShare(models.Model):
  expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="expense_shares")
  participant = models.ForeignKey(Participant, on_delete=models.CASCADE)
  share_amount = models.DecimalField(max_digits=12, decimal_places=2)
  # share_type could be 'equal', 'exact', or weights in future
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name = "Expense Share"
    verbose_name_plural = "Expense Shares"
    ordering = ["-created_at"]

  def __str__(self):
    return f"{self.participant.name} owes {self.share_amount} for {self.expense}"

class Settlement(models.Model):
  event = models.ForeignKey(Event, related_name="settlements", on_delete=models.CASCADE)
  from_participant = models.ForeignKey(Participant, related_name="payments_made", on_delete=models.CASCADE)
  to_participant = models.ForeignKey(Participant, related_name="payments_received", on_delete=models.CASCADE)
  amount = models.DecimalField(max_digits=12, decimal_places=2)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name = "Settlement"
    verbose_name_plural = "Settlements"
    ordering = ["-created_at"]

  def __str__(self):
    return f"{self.from_participant.name} → {self.to_participant.name}: {self.amount}"
