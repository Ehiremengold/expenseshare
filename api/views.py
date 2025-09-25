from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from .serializers import EventSerializer, ExpenseSerializer, BalanceSerializer, ParticipantSerializer, SettlementSerializer
from app.models import Event, Participant, Expense, ExpenseShare
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
import logging

logger = logging.getLogger(__name__)

class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer

    @extend_schema(
        request=EventSerializer,
        responses={
            201: EventSerializer,
            400: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Create Event Example",
                value={
                    "title": "Weekend Trip",
                    "currency": "NGN"
                },
                request_only=True
            ),
            OpenApiExample(
                "Event Response",
                value={
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "title": "Weekend Trip",
                    "currency": "NGN",
                    "created_at": "2025-09-22T12:29:00Z"
                },
                response_only=True
            )
        ],
        description="Create a new event with a title and currency."
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        request=ParticipantSerializer,
        responses={
            201: ParticipantSerializer,
            400: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Add Participant Example",
                value={
                    "name": "Alice",
                    "email": "alice@example.com"
                },
                request_only=True
            ),
            OpenApiExample(
                "Participant Response",
                value={
                    "id": 1,
                    "name": "Alice",
                    "email": "alice@example.com",
                    "created_at": "2025-09-22T12:29:00Z"
                },
                response_only=True
            )
        ],
        description="Add a participant to a specific event."
    )
    @action(detail=True, methods=['post'], url_path='add-participants')
    def add_participant(self, request, pk=None):
        event = self.get_object()
        serializer = ParticipantSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(event=event)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={
            200: ParticipantSerializer(many=True),
            404: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Participants Response",
                value=[
                    {
                        "id": 1,
                        "name": "Alice",
                        "email": "alice@example.com",
                        "created_at": "2025-09-22T12:29:00Z"
                    },
                    {
                        "id": 2,
                        "name": "Bob",
                        "email": "bob@example.com",
                        "created_at": "2025-09-22T12:30:00Z"
                    }
                ],
                response_only=True
            )
        ],
        description="Retrieve a list of all participants for a specific event."
    )
    @action(detail=True, methods=['get'], url_path='participants')
    def get_participants(self, request, pk=None):
        logger.info(f"Received GET request for participants of event {pk}")
        event = self.get_object()
        participants = event.participants.all()
        serializer = ParticipantSerializer(participants, many=True)
        return Response(serializer.data)

    @extend_schema(
        request=ExpenseSerializer,
        responses={
            201: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Add Expense Example",
                value={
                    "payer_id": 5,
                    "amount": "1200.00",
                    "description": "Dinner",
                    "participant_ids": [1, 2, 3, 4]
                },
                request_only=True
            ),
            OpenApiExample(
                "Expense Response",
                value={
                    "id": 1,
                    "payer_id": 5,
                    "amount": "1200.00",
                    "description": "Dinner",
                    "date": "2025-09-22"
                },
                response_only=True
            )
        ],
        description="Add an expense to an event, automatically creating equal expense shares for specified participants."
    )
    @action(detail=True, methods=['post'], url_path='add-expenses')
    def add_expense(self, request, pk=None):
        event = self.get_object()
        serializer = ExpenseSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    # Create expense
                    expense = Expense.objects.create(
                        event=event,
                        payer=serializer.validated_data['payer'],
                        amount=serializer.validated_data['amount'],
                        description=serializer.validated_data.get('description', '')
                    )
                    
                    # Create expense shares
                    participant_ids = serializer.validated_data['participant_ids']
                    share_amount = serializer.validated_data['amount'] / len(participant_ids)
                    
                    for pid in participant_ids:
                        participant = Participant.objects.get(id=pid, event=event)
                        ExpenseShare.objects.create(
                            expense=expense,
                            participant=participant,
                            share_amount=share_amount
                        )
                    
                    return Response({
                        'id': expense.id,
                        'payer_id': expense.payer_id,
                        'amount': expense.amount,
                        'description': expense.description,
                        'date': expense.date
                    }, status=status.HTTP_201_CREATED)
                    
            except Participant.DoesNotExist:
                return Response(
                    {'error': 'One or more participants not found'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={
            200: ExpenseSerializer(many=True),
            404: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Expenses Response",
                value=[
                    {
                        "id": 1,
                        "payer_id": 5,
                        "amount": "1200.00",
                        "description": "Dinner",
                        "date": "2025-09-22",
                        "participant_ids": [1, 2, 3, 4]
                    },
                    {
                        "id": 2,
                        "payer_id": 2,
                        "amount": "500.00",
                        "description": "Hotel",
                        "date": "2025-09-22",
                        "participant_ids": [1, 2]
                    }
                ],
                response_only=True
            )
        ],
        description="Retrieve a list of all expenses for a specific event."
    )
    @action(detail=True, methods=['get'], url_path='get-expenses')
    def get_expenses(self, request, pk=None):
        event = self.get_object()
        expenses = event.expenses.all()
        serializer = ExpenseSerializer(expenses, many=True)
        return Response(serializer.data)

    @extend_schema(
        responses={
            200: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Balances Response",
                value={
                    "balances": [
                        {"participant_id": 1, "name": "Alice", "balance": "900.00"},
                        {"participant_id": 2, "name": "Bob", "balance": "-50.00"}
                    ]
                },
                response_only=True
            )
        ],
        description="Retrieve the balance for each participant in an event, calculated as total paid minus total owed."
    )

    @extend_schema(
            parameters=[
                OpenApiParameter(
                    name='expense_id',
                    type=OpenApiTypes.INT,
                    location=OpenApiParameter.PATH,
                    description='ID of the expense to delete'
                )
        ],
        responses={
            204: None,
            400: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT
        },
        description="Delete a specific expense from an event, including its associated expense shares."
    )
    @action(detail=True, methods=['delete'], url_path='expenses/(?P<expense_id>\d+)')
    def delete_expense(self, request, pk=None, expense_id=None):
        try:
            event = self.get_object()
            expense = Expense.objects.get(id=expense_id, event=event)
            
            with transaction.atomic():
                # Delete associated expense shares
                expense.expense_shares.all().delete()
                # Delete the expense
                expense.delete()
                
            return Response(status=status.HTTP_204_NO_CONTENT)
            
        except Expense.DoesNotExist:
            return Response(
                {'error': 'Expense not found or does not belong to this event'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error deleting expense {expense_id} for event {pk}: {str(e)}")
            return Response(
                {'error': 'An error occurred while deleting the expense'},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'], url_path='balances')
    def get_balances(self, request, pk=None):
        event = self.get_object()
        balances = []
        
        for participant in event.participants.all():
            # Calculate total paid
            total_paid = sum(expense.amount for expense in participant.paid_expenses.all())
            # Calculate total owed
            total_owed = sum(share.share_amount for share in ExpenseShare.objects.filter(participant=participant))
            # Calculate balance
            balance = total_paid - total_owed
            
            balances.append({
                'participant_id': participant.id,
                'name': participant.name,
                'balance': balance
            })
        
        serializer = BalanceSerializer(balances, many=True)
        return Response({'balances': serializer.data})

    @extend_schema(
        responses={
            200: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                "Settlements Response",
                value={
                    "transactions": [
                        {"from_participant": "Alice", "to_participant": "Bob", "amount": "475.00"}
                    ]
                },
                response_only=True
            )
        ],
        description="Retrieve suggested settlement transactions to minimize the number of payments needed to settle balances."
    )
    @action(detail=True, methods=['get'], url_path='settlements')
    def get_settlements(self, request, pk=None):
        event = self.get_object()
        balances = []
        
        # Calculate balances
        for participant in event.participants.all():
            total_paid = sum(expense.amount for expense in participant.paid_expenses.all())
            total_owed = sum(share.share_amount for share in ExpenseShare.objects.filter(participant=participant))
            balances.append({
                'participant': participant,
                'balance': total_paid - total_owed
            })
        
        # Sort balances: negative (debtors) to positive (creditors)
        balances.sort(key=lambda x: x['balance'])
        
        transactions = []
        i, j = 0, len(balances) - 1
        
        # Minimum transaction algorithm
        while i < j:
            debtor = balances[i]
            creditor = balances[j]
            
            if debtor['balance'] == 0:
                i += 1
                continue
            if creditor['balance'] == 0:
                j -= 1
                continue
                
            amount = min(-debtor['balance'], creditor['balance'])
            
            if amount > 0:
                transactions.append({
                    'from_participant': debtor['participant'],
                    'to_participant': creditor['participant'],
                    'amount': amount
                })
                
                balances[i]['balance'] += amount
                balances[j]['balance'] -= amount
                
        serializer = SettlementSerializer(transactions, many=True)
        return Response({'transactions': serializer.data})