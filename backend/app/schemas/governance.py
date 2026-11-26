from typing import Literal

from pydantic import BaseModel

ScopeCategory = Literal["IN_SCOPE", "PRE_OBSO", "SECRET", "UNUSED"]
InstanceRole = Literal["PRIMARY", "SECONDARY", "UNKNOWN"]


class GovernanceRecord(BaseModel):
    record_id: str
    application: str | None = None
    source_instance: str | None = None
    source_hostname: str | None = None
    target_instance: str | None = None
    target_hostname: str | None = None
    obsolescenza: str | None = None
    tibco: str | None = None
    datastage: str | None = None
    refi_code: str | None = None
    nome_sigla_servizio: str | None = None
    ambiente: str | None = None
    prod_no_prod: str | None = None
    porta: str | None = None
    ciat_continuity_level: str | None = None
    ciat_confidentiality: str | None = None
    tribe_unit_coe: str | None = None
    tribe_unit_coe_resp: str | None = None
    itp_ap_coe: str | None = None
    itp_ap_coe_resp: str | None = None
    itp_ap_coe_team: str | None = None
    itp_ap_coe_team_resp: str | None = None
    responsabile_applicativo: str | None = None
    migration_date: str | None = None
    replan_date: str | None = None
    dry_run: str | None = None
    status_activity: str | None = None
    month: str | None = None
    notes: str | None = None
    change_produzione: str | None = None
    macro_categoria: str | None = None
    richiesta_dismissione: str | None = None
    status_dismissione: str | None = None
    email_mandata: str | None = None
    richiesta_flussi: str | None = None
    apertura_flussi: str | None = None
    cft: str | None = None
    confermata: str | None = None

    # Derived domain attributes
    scope_category: ScopeCategory
    instance_role: InstanceRole
    linked_primary_sid: str | None = None
    is_shared_instance: bool
    shared_app_count: int
