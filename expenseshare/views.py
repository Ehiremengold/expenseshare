from decimal import Decimal
from typing import List, Tuple
from decimal import Decimal
from django.db.models import Sum
from ..app.models import Event

def suggest_settlements(balances: dict) -> List[Tuple[str, str, Decimal]]:
  """
  balances: { participant_id_or_name: Decimal(amt) } where sum == 0.
  returns list of (from, to, amount) meaning 'from' pays 'to' `amount`.
  """
  creditors = [(p, amt) for p, amt in balances.items() if amt > 0]
  debtors = [(p, amt) for p, amt in balances.items() if amt < 0]

  creditors.sort(key=lambda x: x[1], reverse=True)  # largest first
  debtors.sort(key=lambda x: x[1])  # most negative first

  i, j = 0, 0
  transactions = []
  while i < len(creditors) and j < len(debtors):
    cred_p, cred_amt = creditors[i]
    debt_p, debt_amt = debtors[j]
    pay = min(cred_amt, -debt_amt)
    # round to 2 decimals for money
    pay = pay.quantize(Decimal("0.01"))
    transactions.append((debt_p, cred_p, pay))

    cred_amt -= pay
    debt_amt += pay

    creditors[i] = (cred_p, cred_amt)
    debtors[j] = (debt_p, debt_amt)

    if cred_amt == 0:
      i += 1
    if debt_amt == 0:
      j += 1

  return transactions



def compute_balances(event: Event):
  """
  Returns dict { participant_id: Decimal(balance) }
  """
  # initialize balances
  balances = {p.id: Decimal('0.00') for p in event.participants.all()}

  for expense in event.expenses.prefetch_related('participants'):
    amount = expense.amount
    participants = list(expense.participants.all())
    k = len(participants)
    if k == 0:
      continue
    share = (amount / k).quantize(Decimal("0.01"))
    for p in participants:
      balances[p.id] -= share
    # payer receives the full amount
    balances[expense.payer_id] += amount

  # normalize tiny rounding issues
  for pid, val in balances.items():
    balances[pid] = val.quantize(Decimal("0.01"))

  return balances
