# -*- coding: utf-8 -*-
##############################################################################
#
#    GNU Health: Phlebotomy Context Filters
#    Copyright (C) 2008-2024 Luis Falcon <falcon@gnuhealth.org>
#    Copyright (C) 2011-2024 GNU Solidario <health@gnusolidario.org>
#
#    This module adds advanced filtering capabilities to the Phlebotomy
#    screen for efficient sample handling in high-volume laboratory operations.
#
##############################################################################

from datetime import datetime, time as dt_time
from trytond.model import ModelView, fields
from trytond.pool import Pool
from trytond.transaction import Transaction


class PhlebotomyRequestContext(ModelView):
    """Phlebotomy Request Context

    Provides filter fields on the Phlebotomy screen so users can quickly
    search and filter records by visit/order number, sample ID, patient name,
    test name, date range, and health facility.

    All filters work independently and in combination. The default view
    shows today's pending phlebotomy records for the user's health center.
    """
    __name__ = 'gnuhealth.phlebotomy.request.context'

    from_date = fields.Date(
        'From Date',
        help="Start of the date range filter.\n"
             "Leave empty to show records from the earliest date."
    )
    to_date = fields.Date(
        'To Date',
        help="End of the date range filter.\n"
             "Leave empty to show records up to the latest date."
    )
    health_center = fields.Many2One(
        'gnuhealth.institution', 'Location',
        help="Filter phlebotomy records by health facility.\n"
             "Only locations assigned to you will be available."
    )
    visit_number = fields.Char(
        'Visit / Order No',
        help="Filter by visit number or lab order number.\n"
             "Partial matching is supported."
    )
    sample_id = fields.Char(
        'Sample ID / Lab ID',
        help="Filter by sample identifier or lab ID.\n"
             "Partial matching is supported."
    )
    patient_name = fields.Char(
        'Patient Name',
        help="Filter by patient name (given, family, or full name).\n"
             "Partial matching is supported."
    )
    test_name = fields.Char(
        'Test Name',
        help="Filter by lab test name or code.\n"
             "Partial matching is supported."
    )

    @staticmethod
    def default_from_date():
        Date_ = Pool().get('ir.date')
        return Date_.today()

    @staticmethod
    def default_to_date():
        Date_ = Pool().get('ir.date')
        return Date_.today()

    @staticmethod
    def default_health_center():
        """Return the primary health facility of the current user."""
        User = Pool().get('res.user')
        user = User(Transaction().user)
        if hasattr(user, 'health_center') and user.health_center:
            return user.health_center.id
        return None

    @classmethod
    def fields_view_get(cls, view_id=None, view_type='form'):
        """Restrict the health_center dropdown to the user's allowed locations."""
        result = super().fields_view_get(view_id=view_id, view_type=view_type)

        User = Pool().get('res.user')
        user = User(Transaction().user)

        allowed_location_ids = []
        if hasattr(user, 'health_center') and user.health_center:
            allowed_location_ids.append(user.health_center.id)
        if hasattr(user, 'locations') and user.locations:
            allowed_location_ids.extend([loc.id for loc in user.locations])

        # Deduplicate
        allowed_location_ids = list(set(allowed_location_ids))

        if allowed_location_ids and 'fields' in result:
            if 'health_center' in result['fields']:
                result['fields']['health_center']['domain'] = [
                    ('id', 'in', allowed_location_ids)
                ]

        return result
