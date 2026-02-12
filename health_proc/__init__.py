# -*- coding: utf-8 -*-
##############################################################################
#
#    GNU Health: health_proc module __init__
#
#    This file shows which classes need to be registered for the
#    phlebotomy filter feature.  Merge into your existing __init__.py.
#
##############################################################################

from trytond.pool import Pool

from . import phlebotomy_context
from . import phlebotomy_search_domain


def register():
    Pool.register(
        phlebotomy_context.PhlebotomyRequestContext,
        phlebotomy_search_domain.GnuHealthPatientLabTestPhlebotomy,
        module='health_proc', type_='model')
