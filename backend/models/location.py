"""
FIXCONNECT - Location & Service Area Models
Zero external maps API. Pure local storage of coordinates and coverage.
"""

from backend.extensions import db


class ServiceArea(db.Model):
    __tablename__ = 'service_areas'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), nullable=False)
    area_name = db.Column(db.String(100), nullable=False, index=True)
    pincode = db.Column(db.String(10), nullable=False, index=True)
    city = db.Column(db.String(100), default='Vijayawada', nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'technician_id': self.technician_id,
            'area_name': self.area_name,
            'pincode': self.pincode,
            'city': self.city
        }
