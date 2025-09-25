# expenses/admin.py
from django.contrib import admin
from .models import Event, Participant, Expense, ExpenseShare, Settlement


class ParticipantInline(admin.TabularInline):
  model = Participant
  extra = 1
  fields = ('name', 'email')


class ExpenseShareInline(admin.TabularInline):
  model = ExpenseShare
  extra = 0
  readonly_fields = ('share_amount',)
  fields = ('participant', 'share_amount')


class ExpenseInline(admin.TabularInline):
  model = Expense
  extra = 1
  fields = ('payer', 'amount', 'description', 'date')
  readonly_fields = ('date',)
  inlines = [ExpenseShareInline]


class SettlementInline(admin.TabularInline):
  model = Settlement
  extra = 0
  readonly_fields = ('amount', 'created_at')
  fields = ('from_participant', 'to_participant', 'amount', 'created_at')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
  list_display = ('title', 'currency', 'created_at')
  list_filter = ('currency', 'created_at')
  search_fields = ('title',)
  inlines = [ParticipantInline, ExpenseInline, SettlementInline]
  readonly_fields = ('id', 'created_at')


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
  list_display = ('name', 'email', 'event', 'created_at')
  list_filter = ('event', 'created_at')
  search_fields = ('name', 'email')
  list_select_related = ('event',)
  readonly_fields = ('created_at',)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
  list_display = ('description', 'payer', 'amount', 'event', 'date')
  list_filter = ('event', 'date', 'payer')
  search_fields = ('description', 'payer__name')
  list_select_related = ('event', 'payer')
  inlines = [ExpenseShareInline]
  readonly_fields = ('date',)


@admin.register(ExpenseShare)
class ExpenseShareAdmin(admin.ModelAdmin):
  list_display = ('expense', 'participant', 'share_amount', 'created_at')
  list_filter = ('expense__event', 'created_at')
  search_fields = ('participant__name', 'expense__description')
  list_select_related = ('expense', 'participant', 'expense__event')
  readonly_fields = ('created_at',)


# @admin.register(Settlement)
# class SettlementAdmin(admin.ModelAdmin):
#   list_display = ('from_participant', 'to_participant', 'amount', 'event', 'created_at')
#   list_filter = ('event', 'created_at')
#   search_fields = ('from_participant__name', 'to_participant__name')
#   list_select_related = ('event', 'from_participant', 'to_participant')
#   readonly_fields = ('created_at',)