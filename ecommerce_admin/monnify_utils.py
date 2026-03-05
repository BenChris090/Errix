import urllib.request
import json
import base64
import uuid
import time
from decimal import Decimal
from django.db.models import Q
from .models import PaymentMethod, Transaction, Order


class MonnifyPayment:
    def __init__(self):
        try:
            monnify_method = PaymentMethod.objects.filter(
                Q(name__icontains="monnify") |
                Q(settings__gateway_name="monnify"),
                status="active"
            ).first()

            if not monnify_method:
                raise Exception("No active Monnify payment method found")

            if not monnify_method.settings:
                raise Exception("Monnify settings missing")

            settings_data = monnify_method.settings

            self.api_key = settings_data.get("api_key")
            self.secret_key = settings_data.get("secret_key")
            self.contract_code = settings_data.get("contract_code")
            self.base_url = settings_data.get(
                "base_url", "https://api.monnify.com"
            )

            if not self.api_key or not self.secret_key or not self.contract_code:
                raise Exception("Incomplete Monnify credentials")

            credentials = f"{self.api_key}:{self.secret_key}"
            self.auth_header = base64.b64encode(
                credentials.encode()
            ).decode()

        except Exception as e:
            raise Exception(f"Monnify configuration error: {str(e)}")

    def initialize_transaction(
        self,
        customer_email,
        customer_name,
        amount,
        reference,
        callback_url,
        metadata=None
    ):
        url = f"{self.base_url}/api/v1/merchant/transactions/init-transaction"

        payload = {
            "amount": float(amount),
            "customerEmail": customer_email,
            "customerName": customer_name,
            "paymentReference": reference,
            "paymentDescription": "Checkout payment",
            "currencyCode": "NGN",
            "contractCode": self.contract_code,
            "redirectUrl": callback_url,
            "paymentMethods": ["CARD", "ACCOUNT_TRANSFER"]
        }

        if metadata:
            payload["metaData"] = metadata

        data = json.dumps(payload).encode("utf-8")

        req = urllib.request.Request(url, data=data)
        req.add_header("Authorization", f"Basic {self.auth_header}")
        req.add_header("Content-Type", "application/json")

        try:
            with urllib.request.urlopen(req) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise Exception(f"Monnify initialization error: {str(e)}")

    def verify_transaction(self, reference):
        url = f"{self.base_url}/api/v2/transactions/{reference}"

        req = urllib.request.Request(url)
        req.add_header("Authorization", f"Basic {self.auth_header}")
        req.add_header("Content-Type", "application/json")

        try:
            with urllib.request.urlopen(req) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise Exception(f"Monnify verification error: {str(e)}")

    def create_transaction_record(self, monnify_response, transaction_type):
        try:
            body = monnify_response.get("responseBody", {})

            return Transaction.objects.create(
                transaction_id=body.get("paymentReference", str(uuid.uuid4())),
                transaction_type=transaction_type,
                amount=Decimal(str(body.get("amount", 0))),
                currency="NGN",
                status="success" if body.get("paymentStatus") == "PAID" else "pending",
                payment_method="monnify",
                gateway_response=monnify_response
            )
        except Exception as e:
            raise Exception(f"Transaction record error: {str(e)}")

    def process_webhook(self, webhook_payload):
        try:
            event_type = webhook_payload.get("eventType")
            data = webhook_payload.get("eventData", {})

            if event_type != "SUCCESSFUL_TRANSACTION":
                return False

            reference = data.get("paymentReference")
            if not reference:
                return False

            verification = self.verify_transaction(reference)
            body = verification.get("responseBody", {})

            if body.get("paymentStatus") != "PAID":
                return False

            try:
                transaction = Transaction.objects.get(
                    transaction_id=reference
                )
                transaction.status = "success"
                transaction.gateway_response = webhook_payload
                transaction.save()

                if transaction.order:
                    transaction.order.payment_status = "paid"
                    transaction.order.save()

                return True

            except Transaction.DoesNotExist:
                return False

        except Exception as e:
            raise Exception(f"Webhook processing error: {str(e)}")


def generate_reference():
    return f"MN_{uuid.uuid4().hex[:8].upper()}_{int(time.time())}"


def format_amount_for_monnify(amount):
    return Decimal(str(amount))
