"""
FIXCONNECT - Internal Simulated Payment Model
Strictly ZERO external payment gateways. Internal transaction ledger only.
"""

from datetime import datetime
from backend.extensions import db


class Payment(db.Model):
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='RESTRICT'), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_type = db.Column(db.Enum('INSPECTION_ONLY', 'FULL_REPAIR', name='payment_types'), nullable=False)
    payment_method = db.Column(db.Enum('CASH', 'UPI_SIMULATION', 'CARD_SIMULATION', name='payment_methods'), default='UPI_SIMULATION', nullable=False)
    payment_status = db.Column(db.Enum('PENDING', 'COMPLETED', 'FAILED', 'REFUNDED', name='payment_statuses'), default='COMPLETED', nullable=False, index=True)
    transaction_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    receipt_data = db.Column(db.Text)
    paid_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'customer_name': self.customer.name if hasattr(self, 'customer') and self.customer else None,
            'amount': float(self.amount),
            'payment_type': self.payment_type,
            'payment_method': self.payment_method,
            'payment_status': self.payment_status,
            'transaction_id': self.transaction_id,
            'receipt_data': self.receipt_data,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
