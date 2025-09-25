from rest_framework import serializers
from app.models import Event, Participant, Expense, ExpenseShare, Settlement

class EventSerializer(serializers.ModelSerializer):
  class Meta:
    model =  Event
    fields = ["id", "title", "currency", "created_at"]
    read_only_fields = ["id", "created_at"]

class ParticipantSerializer(serializers.ModelSerializer):
  class Meta:
    model = Participant
    fields = ["id", "name", "email", "created_at"]
    read_only_fields = ['id', 'created_at']

class ExpenseSerializer(serializers.ModelSerializer):
    payer_id = serializers.PrimaryKeyRelatedField(
        queryset=Participant.objects.all(),
        source='payer',  
        write_only=True
    )
    payer = ParticipantSerializer(read_only=True)
    participant_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True
    )

    class Meta:
        model = Expense
        fields = ['id','payer','payer_id', 'amount', 'description', 'date', 'participant_ids']
        read_only_fields = ['id', 'date']


class BalanceSerializer(serializers.Serializer):
    participant_id = serializers.IntegerField()
    name = serializers.CharField()
    balance = serializers.DecimalField(max_digits=12, decimal_places=2)

class SettlementSerializer(serializers.Serializer):
    from_participant = serializers.CharField(source='from_participant.name')
    to_participant = serializers.CharField(source='to_participant.name')
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)