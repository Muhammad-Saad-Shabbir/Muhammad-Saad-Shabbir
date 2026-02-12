# -*- coding: utf-8 -*-
##############################################################################
#
#    GNU Health: Phlebotomy Search Domain Integration
#    Extends GnuHealthPatientLabTest.search_domain to support the new
#    phlebotomy context filters.
#
##############################################################################

import logging
from datetime import datetime, time as dt_time

import pytz
from trytond.pool import Pool, PoolMeta
from trytond.transaction import Transaction

logger = logging.getLogger(__name__)


class GnuHealthPatientLabTestPhlebotomy(metaclass=PoolMeta):
    """Extend GnuHealthPatientLabTest with phlebotomy filter support.

    This mixin adds filtering logic for visit/order number, sample ID,
    patient name, and test name to the existing search_domain method.
    It is designed to integrate cleanly with the existing date range and
    health_center filtering already present on the class.
    """
    __name__ = 'gnuhealth.patient.lab.test'

    @classmethod
    def search_domain(cls, domain, tables=None, active_test=True):
        """Augment the domain with phlebotomy context filters.

        The context keys consumed here are set by
        PhlebotomyRequestContext and passed through the Tryton action
        context.

        Filters applied:
        - from_date / to_date  (already handled by base; included here
          for completeness if this mixin is loaded standalone)
        - health_center         (already handled by base)
        - visit_number          (ilike on request field)
        - sample_id             (ilike on sample.name)
        - patient_name          (ilike on patient name / family / given)
        - test_name             (ilike on test type name / code)

        All text filters use case-insensitive partial matching (ilike)
        so users can type a fragment and get results immediately.
        """
        ctx = Transaction().context
        domain = list(domain)

        # --- Date range ---------------------------------------------------
        from_date = ctx.get('from_date')
        to_date = ctx.get('to_date')
        health_center = ctx.get('health_center')

        if from_date:
            start_dt = datetime.combine(from_date, dt_time.min)
            domain.append(['OR',
                ('create_date', '>=', start_dt),
                ('write_date', '>=', start_dt),
            ])

        if to_date:
            end_dt = datetime.combine(to_date, dt_time.max)
            domain.append(['OR',
                ('create_date', '<=', end_dt),
                ('write_date', '<=', end_dt),
            ])

        # --- Health center / location -------------------------------------
        if health_center:
            domain.append(('health_center', '=', health_center))
        else:
            User = Pool().get('res.user')
            user = User(Transaction().user)
            allowed_location_ids = []
            if hasattr(user, 'health_center') and user.health_center:
                allowed_location_ids.append(user.health_center.id)
            if hasattr(user, 'locations') and user.locations:
                allowed_location_ids.extend(
                    [loc.id for loc in user.locations])
            if allowed_location_ids:
                allowed_location_ids = list(set(allowed_location_ids))
                domain.append(
                    ('health_center', 'in', allowed_location_ids))

        # --- Visit / Order Number -----------------------------------------
        visit_number = ctx.get('visit_number')
        if visit_number:
            visit_number = visit_number.strip()
            if visit_number:
                domain.append(
                    ('request', 'ilike', '%{}%'.format(visit_number)))

        # --- Sample ID / Lab ID -------------------------------------------
        sample_id = ctx.get('sample_id')
        if sample_id:
            sample_id = sample_id.strip()
            if sample_id:
                domain.append(
                    ('sample.name', 'ilike', '%{}%'.format(sample_id)))

        # --- Patient Name -------------------------------------------------
        patient_name = ctx.get('patient_name')
        if patient_name:
            patient_name = patient_name.strip()
            if patient_name:
                domain.append(['OR',
                    ('patient_id.name.name',
                     'ilike', '%{}%'.format(patient_name)),
                    ('patient_id.name.lastname',
                     'ilike', '%{}%'.format(patient_name)),
                    ('patient_id.name.person_names.given',
                     'ilike', '%{}%'.format(patient_name)),
                    ('patient_id.name.person_names.family',
                     'ilike', '%{}%'.format(patient_name)),
                ])

        # --- Test Name ----------------------------------------------------
        test_name = ctx.get('test_name')
        if test_name:
            test_name = test_name.strip()
            if test_name:
                domain.append(['OR',
                    ('name.name', 'ilike', '%{}%'.format(test_name)),
                    ('name.code', 'ilike', '%{}%'.format(test_name)),
                ])

        return super().search_domain(
            domain, tables=tables, active_test=active_test)
