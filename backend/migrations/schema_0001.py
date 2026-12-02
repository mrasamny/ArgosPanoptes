"""DDL of the baseline revision 0001 (database design v1.0, §5 – §7).

Kept as data, separate from the Alembic revision file, so the schema tests can
read the trigger list and the table list without running a migration.

Conventions (database design §3): InnoDB, utf8mb4_0900_ai_ci, DATETIME(6) in UTC,
exact DECIMAL numbers only (DB-06), composite same-unit foreign keys (DB-10).
"""

from __future__ import annotations

T = "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci"


# Version-table foreign key to term(id, sequence): sessions have no sequence, so a
# version can only be effective from a term (database design §5.3).
def _eff(table: str, nullable: bool = False) -> str:
    null = "NULL" if nullable else "NOT NULL"
    return f"""
  effective_from_term_id BIGINT UNSIGNED {null},
  effective_from_seq INT {null}"""


def _eff_fk(table: str) -> str:
    return f""",
  CONSTRAINT fk_{table}_eff FOREIGN KEY (effective_from_term_id, effective_from_seq)
    REFERENCES term (id, sequence) ON UPDATE CASCADE"""


def _rev_fk(table: str, column: str = "revision_no") -> str:
    return f""",
  CONSTRAINT fk_{table}_{column} FOREIGN KEY ({column}) REFERENCES revision (revision_no)"""


def _user_fk(table: str, column: str) -> str:
    return f""",
  CONSTRAINT fk_{table}_{column} FOREIGN KEY ({column}) REFERENCES user_account (id)"""


TABLES: list[tuple[str, str]] = []


def table(name: str, body: str) -> None:
    TABLES.append((name, f"CREATE TABLE {name} ({body}\n) {T}"))


# --- 5.11 Revision clock (first: every revision_no references it) ------------------
table(
    "revision_clock",
    """
  id TINYINT UNSIGNED NOT NULL,
  last_revision_no BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  CONSTRAINT ck_revision_clock_single CHECK (id = 1)""",
)

# --- 5.1 Identity ------------------------------------------------------------------
table(
    "user_account",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  username VARCHAR(100) NOT NULL,
  display_name VARCHAR(200) NOT NULL,
  email VARCHAR(254) NULL,
  status ENUM('active','deactivated') NOT NULL DEFAULT 'active',
  local_login_enabled BOOL NOT NULL DEFAULT TRUE,
  oidc_login_enabled BOOL NOT NULL DEFAULT TRUE,
  is_break_glass BOOL NOT NULL DEFAULT FALSE,
  break_glass_key TINYINT AS (IF(is_break_glass, 1, NULL)) STORED,
  created_at DATETIME(6) NOT NULL,
  updated_at DATETIME(6) NOT NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_user_account_username (username),
  UNIQUE KEY uq_user_account_break_glass (break_glass_key),
  KEY ix_user_account_email (email)""",
)

table(
    "revision",
    """
  revision_no BIGINT UNSIGNED NOT NULL,
  recorded_at DATETIME(6) NOT NULL,
  actor_user_id BIGINT UNSIGNED NULL,
  kind VARCHAR(40) NOT NULL,
  PRIMARY KEY (revision_no)"""
    + _user_fk("revision", "actor_user_id"),
)

table(
    "local_credential",
    """
  user_id BIGINT UNSIGNED NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  must_change_password BOOL NOT NULL DEFAULT FALSE,
  password_changed_at DATETIME(6) NOT NULL,
  failed_attempts SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  locked_until DATETIME(6) NULL,
  PRIMARY KEY (user_id)"""
    + _user_fk("local_credential", "user_id"),
)

table(
    "totp_credential",
    """
  user_id BIGINT UNSIGNED NOT NULL,
  secret_ciphertext VARBINARY(255) NOT NULL,
  key_id VARCHAR(32) NOT NULL,
  verified_at DATETIME(6) NULL,
  last_used_step BIGINT NULL,
  PRIMARY KEY (user_id)"""
    + _user_fk("totp_credential", "user_id"),
)

table(
    "oidc_identity",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  issuer VARCHAR(255) NOT NULL,
  subject VARCHAR(255) NOT NULL,
  link_method ENUM('administrator','verified_email') NOT NULL,
  linked_at DATETIME(6) NOT NULL,
  linked_by BIGINT UNSIGNED NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_oidc_identity_issuer_subject (issuer, subject)"""
    + _user_fk("oidc_identity", "user_id")
    + _user_fk("oidc_identity", "linked_by"),
)

table(
    "user_session",
    """
  id BINARY(32) NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  auth_method ENUM('local','oidc') NOT NULL,
  mfa_satisfied BOOL NOT NULL DEFAULT FALSE,
  csrf_token_hash BINARY(32) NOT NULL,
  created_at DATETIME(6) NOT NULL,
  last_activity_at DATETIME(6) NOT NULL,
  absolute_expiry_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  KEY ix_user_session_user_method (user_id, auth_method),
  KEY ix_user_session_expiry (absolute_expiry_at),
  CONSTRAINT fk_user_session_user_id FOREIGN KEY (user_id) REFERENCES user_account (id)
    ON DELETE CASCADE""",
)

table(
    "auth_throttle",
    """
  key_hash BINARY(32) NOT NULL,
  failures SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  window_started_at DATETIME(6) NOT NULL,
  locked_until DATETIME(6) NULL,
  PRIMARY KEY (key_hash)""",
)

# --- 5.3 Organization and terms ------------------------------------------------------
table(
    "org_unit",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  unit_type ENUM('college','department') NOT NULL,
  code VARCHAR(20) NOT NULL,
  name VARCHAR(200) NOT NULL,
  parent_id BIGINT UNSIGNED NULL,
  status ENUM('active','inactive') NOT NULL DEFAULT 'active',
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_org_unit_code (code),
  CONSTRAINT fk_org_unit_parent FOREIGN KEY (parent_id) REFERENCES org_unit (id),
  CONSTRAINT ck_org_unit_college_no_parent CHECK (unit_type <> 'college' OR parent_id IS NULL)""",
)

table(
    "program",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code VARCHAR(20) NOT NULL,
  name VARCHAR(200) NOT NULL,
  level ENUM('undergraduate','graduate') NOT NULL,
  owning_unit_id BIGINT UNSIGNED NOT NULL,
  status ENUM('active','discontinued') NOT NULL DEFAULT 'active',
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_program_code (code),
  CONSTRAINT fk_program_owning_unit FOREIGN KEY (owning_unit_id) REFERENCES org_unit (id)""",
)

table(
    "term",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  parent_term_id BIGINT UNSIGNED NULL,
  code VARCHAR(20) NOT NULL,
  name VARCHAR(100) NOT NULL,
  term_type ENUM('fall','spring','summer','winter','session') NOT NULL,
  academic_year CHAR(9) NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  sequence INT NULL,
  status ENUM('planned','active','closed') NOT NULL DEFAULT 'planned',
  submission_deadline DATE NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_term_code (code),
  UNIQUE KEY uq_term_sequence (sequence),
  UNIQUE KEY uq_term_id_sequence (id, sequence),
  CONSTRAINT fk_term_parent FOREIGN KEY (parent_term_id) REFERENCES term (id),
  CONSTRAINT ck_term_sequence_iff_term CHECK ((parent_term_id IS NULL) = (sequence IS NOT NULL)),
  CONSTRAINT ck_term_session_iff_child CHECK ((parent_term_id IS NULL) = (term_type <> 'session')),
  CONSTRAINT ck_term_dates CHECK (end_date >= start_date)""",
)

table(
    "period",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code VARCHAR(30) NOT NULL,
  name VARCHAR(100) NOT NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_period_code (code)""",
)

table(
    "period_term",
    """
  period_id BIGINT UNSIGNED NOT NULL,
  term_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (period_id, term_id),
  KEY ix_period_term_term (term_id),
  CONSTRAINT fk_period_term_period FOREIGN KEY (period_id) REFERENCES period (id),
  CONSTRAINT fk_period_term_term FOREIGN KEY (term_id) REFERENCES term (id)""",
)

# --- 5.2 Access ----------------------------------------------------------------------
table(
    "role_assignment",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  role ENUM('administrator','director','stakeholder') NOT NULL,
  access ENUM('manage','read') NOT NULL,
  scope_type ENUM('institution','org_unit','program') NOT NULL,
  org_unit_id BIGINT UNSIGNED NULL,
  program_id BIGINT UNSIGNED NULL,
  scope_key VARCHAR(40) AS (CONCAT(scope_type, ':', COALESCE(org_unit_id, program_id, 0))) STORED,
  granted_at DATETIME(6) NOT NULL,
  granted_by BIGINT UNSIGNED NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_role_assignment (user_id, role, access, scope_key),
  CONSTRAINT fk_role_assignment_org_unit FOREIGN KEY (org_unit_id) REFERENCES org_unit (id),
  CONSTRAINT fk_role_assignment_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT ck_role_assignment_scope CHECK (
    (scope_type = 'institution' AND org_unit_id IS NULL AND program_id IS NULL)
    OR (scope_type = 'org_unit' AND org_unit_id IS NOT NULL AND program_id IS NULL)
    OR (scope_type = 'program' AND program_id IS NOT NULL AND org_unit_id IS NULL)),
  CONSTRAINT ck_role_assignment_admin CHECK (
    role <> 'administrator' OR (scope_type = 'institution' AND access = 'manage')),
  CONSTRAINT ck_role_assignment_stakeholder CHECK (role <> 'stakeholder' OR access = 'read')"""
    + _user_fk("role_assignment", "user_id")
    + _user_fk("role_assignment", "granted_by"),
)

# --- 5.4 Curriculum ------------------------------------------------------------------
# course.responsible_program_id's foreign key to program_course is added after
# program_course exists (the two reference each other).
table(
    "course",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  subject VARCHAR(10) NOT NULL,
  number VARCHAR(10) NOT NULL,
  title VARCHAR(200) NOT NULL,
  credits DECIMAL(4,2) NOT NULL,
  owning_unit_id BIGINT UNSIGNED NOT NULL,
  first_effective_term_id BIGINT UNSIGNED NOT NULL,
  status ENUM('active','inactive') NOT NULL DEFAULT 'active',
  responsible_program_id BIGINT UNSIGNED NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_course_subject_number (subject, number),
  CONSTRAINT fk_course_owning_unit FOREIGN KEY (owning_unit_id) REFERENCES org_unit (id),
  CONSTRAINT fk_course_first_term FOREIGN KEY (first_effective_term_id) REFERENCES term (id)""",
)

table(
    "program_course",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_id BIGINT UNSIGNED NOT NULL,
  course_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_program_course (course_id, program_id),
  KEY ix_program_course_program (program_id),
  CONSTRAINT fk_program_course_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT fk_program_course_course FOREIGN KEY (course_id) REFERENCES course (id)""",
)

table(
    "program_course_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_course_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,"""
    + _eff("program_course_version")
    + """,
  revision_no BIGINT UNSIGNED NOT NULL,
  active BOOL NOT NULL,
  requirement ENUM('required','elective') NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_program_course_version (program_course_id, version_no),
  KEY ix_program_course_version_eff (program_course_id, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_program_course_version_pc FOREIGN KEY (program_course_id)
    REFERENCES program_course (id)"""
    + _eff_fk("program_course_version")
    + _rev_fk("program_course_version"),
)

table(
    "clo",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id BIGINT UNSIGNED NOT NULL,
  replaces_clo_id BIGINT UNSIGNED NULL,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_clo_id_course (id, course_id),
  CONSTRAINT fk_clo_course FOREIGN KEY (course_id) REFERENCES course (id),
  CONSTRAINT fk_clo_replaces FOREIGN KEY (replaces_clo_id) REFERENCES clo (id)""",
)

_OUTCOME_VERSION_COMMON = (
    """
  version_no INT UNSIGNED NOT NULL,"""
    + _eff("x")
    + """,
  revision_no BIGINT UNSIGNED NOT NULL,
  change_class ENUM('initial','correction','revision','discontinuation') NOT NULL,
  comparable_to_previous BOOL NULL,
  status ENUM('active','discontinued') NOT NULL,
  code VARCHAR(20) NOT NULL,"""
)

table(
    "clo_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  clo_id BIGINT UNSIGNED NOT NULL,"""
    + _OUTCOME_VERSION_COMMON
    + """
  description TEXT NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_clo_version (clo_id, version_no),
  KEY ix_clo_version_eff (clo_id, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_clo_version_clo FOREIGN KEY (clo_id) REFERENCES clo (id),
  CONSTRAINT ck_clo_version_comparable CHECK (
    (change_class = 'revision') = (comparable_to_previous IS NOT NULL))"""
    + _eff_fk("clo_version")
    + _rev_fk("clo_version"),
)

table(
    "accreditation_agency",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_accreditation_agency_name (name)""",
)

table(
    "framework",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  agency_id BIGINT UNSIGNED NOT NULL,
  name VARCHAR(100) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_framework (agency_id, name),
  CONSTRAINT fk_framework_agency FOREIGN KEY (agency_id) REFERENCES accreditation_agency (id)""",
)

table(
    "framework_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  framework_id BIGINT UNSIGNED NOT NULL,
  label VARCHAR(40) NOT NULL,
  effective_from_term_id BIGINT UNSIGNED NOT NULL,
  effective_to_term_id BIGINT UNSIGNED NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_framework_version (framework_id, label),
  CONSTRAINT fk_framework_version_framework FOREIGN KEY (framework_id) REFERENCES framework (id),
  CONSTRAINT fk_framework_version_from FOREIGN KEY (effective_from_term_id) REFERENCES term (id),
  CONSTRAINT fk_framework_version_to FOREIGN KEY (effective_to_term_id) REFERENCES term (id)""",
)

table(
    "accreditation_outcome",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  framework_version_id BIGINT UNSIGNED NOT NULL,
  code VARCHAR(20) NOT NULL,
  text TEXT NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_accreditation_outcome (framework_version_id, code),
  CONSTRAINT fk_accreditation_outcome_fv FOREIGN KEY (framework_version_id)
    REFERENCES framework_version (id)""",
)

table(
    "plo",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_id BIGINT UNSIGNED NOT NULL,
  replaces_plo_id BIGINT UNSIGNED NULL,
  adopted_outcome_id BIGINT UNSIGNED NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_plo_id_program (id, program_id),
  CONSTRAINT fk_plo_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT fk_plo_replaces FOREIGN KEY (replaces_plo_id) REFERENCES plo (id),
  CONSTRAINT fk_plo_adopted_outcome FOREIGN KEY (adopted_outcome_id)
    REFERENCES accreditation_outcome (id)""",
)

table(
    "plo_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  plo_id BIGINT UNSIGNED NOT NULL,"""
    + _OUTCOME_VERSION_COMMON
    + """
  title VARCHAR(200) NOT NULL,
  description TEXT NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_plo_version (plo_id, version_no),
  KEY ix_plo_version_eff (plo_id, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_plo_version_plo FOREIGN KEY (plo_id) REFERENCES plo (id),
  CONSTRAINT ck_plo_version_comparable CHECK (
    (change_class = 'revision') = (comparable_to_previous IS NOT NULL))"""
    + _eff_fk("plo_version")
    + _rev_fk("plo_version"),
)

table(
    "clo_plo_mapping",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_id BIGINT UNSIGNED NOT NULL,
  clo_id BIGINT UNSIGNED NOT NULL,
  plo_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_clo_plo_mapping (clo_id, plo_id),
  KEY ix_clo_plo_mapping_plo (plo_id, clo_id),
  CONSTRAINT fk_clo_plo_mapping_clo FOREIGN KEY (clo_id) REFERENCES clo (id),
  CONSTRAINT fk_clo_plo_mapping_plo_program FOREIGN KEY (plo_id, program_id)
    REFERENCES plo (id, program_id)""",
)

table(
    "clo_plo_mapping_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  mapping_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,"""
    + _eff("clo_plo_mapping_version")
    + """,
  revision_no BIGINT UNSIGNED NOT NULL,
  active BOOL NOT NULL,
  confirmation ENUM('confirmed','needs_confirmation') NOT NULL,
  confirmed_clo_version_id BIGINT UNSIGNED NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_clo_plo_mapping_version (mapping_id, version_no),
  KEY ix_clo_plo_mapping_version_eff (mapping_id, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_clo_plo_mapping_version_mapping FOREIGN KEY (mapping_id)
    REFERENCES clo_plo_mapping (id),
  CONSTRAINT fk_clo_plo_mapping_version_clo_version FOREIGN KEY (confirmed_clo_version_id)
    REFERENCES clo_version (id)"""
    + _eff_fk("clo_plo_mapping_version")
    + _rev_fk("clo_plo_mapping_version"),
)

table(
    "plo_outcome_mapping",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  plo_id BIGINT UNSIGNED NOT NULL,
  outcome_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_plo_outcome_mapping (plo_id, outcome_id),
  KEY ix_plo_outcome_mapping_outcome (outcome_id),
  CONSTRAINT fk_plo_outcome_mapping_plo FOREIGN KEY (plo_id) REFERENCES plo (id),
  CONSTRAINT fk_plo_outcome_mapping_outcome FOREIGN KEY (outcome_id)
    REFERENCES accreditation_outcome (id)""",
)

table(
    "plo_outcome_mapping_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  mapping_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,"""
    + _eff("plo_outcome_mapping_version")
    + """,
  revision_no BIGINT UNSIGNED NOT NULL,
  active BOOL NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_plo_outcome_mapping_version (mapping_id, version_no),
  KEY ix_plo_outcome_mapping_version_eff (mapping_id, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_plo_outcome_mapping_version_mapping FOREIGN KEY (mapping_id)
    REFERENCES plo_outcome_mapping (id)"""
    + _eff_fk("plo_outcome_mapping_version")
    + _rev_fk("plo_outcome_mapping_version"),
)

table(
    "expected_evidence",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_id BIGINT UNSIGNED NOT NULL,
  clo_id BIGINT UNSIGNED NOT NULL,
  term_id BIGINT UNSIGNED NULL,
  period_id BIGINT UNSIGNED NULL,
  term_key BIGINT UNSIGNED AS (COALESCE(term_id, 0)) STORED,
  period_key BIGINT UNSIGNED AS (COALESCE(period_id, 0)) STORED,
  designated_by BIGINT UNSIGNED NOT NULL,
  designated_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_expected_evidence (program_id, clo_id, term_key, period_key),
  CONSTRAINT fk_expected_evidence_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT fk_expected_evidence_clo FOREIGN KEY (clo_id) REFERENCES clo (id),
  CONSTRAINT fk_expected_evidence_term FOREIGN KEY (term_id) REFERENCES term (id),
  CONSTRAINT fk_expected_evidence_period FOREIGN KEY (period_id) REFERENCES period (id),
  CONSTRAINT ck_expected_evidence_one_scope CHECK ((term_id IS NULL) <> (period_id IS NULL))"""
    + _user_fk("expected_evidence", "designated_by"),
)

# --- 5.5 Sections ----------------------------------------------------------------------
table(
    "section_group",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id BIGINT UNSIGNED NOT NULL,
  term_id BIGINT UNSIGNED NOT NULL,
  label VARCHAR(100) NOT NULL,
  canvas_course_id VARCHAR(40) NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_section_group_id_course_term (id, course_id, term_id),
  CONSTRAINT fk_section_group_course FOREIGN KEY (course_id) REFERENCES course (id),
  CONSTRAINT fk_section_group_term FOREIGN KEY (term_id) REFERENCES term (id)""",
)

table(
    "section",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_id BIGINT UNSIGNED NOT NULL,
  term_id BIGINT UNSIGNED NOT NULL,
  section_number VARCHAR(10) NOT NULL,
  crn VARCHAR(10) NULL,
  canvas_section_id VARCHAR(40) NULL,
  section_group_id BIGINT UNSIGNED NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_section_number (course_id, term_id, section_number),
  UNIQUE KEY uq_section_crn (term_id, crn),
  UNIQUE KEY uq_section_id_course_term (id, course_id, term_id),
  CONSTRAINT fk_section_course FOREIGN KEY (course_id) REFERENCES course (id),
  CONSTRAINT fk_section_term FOREIGN KEY (term_id) REFERENCES term (id),
  CONSTRAINT fk_section_group_same_course_term FOREIGN KEY (section_group_id, course_id, term_id)
    REFERENCES section_group (id, course_id, term_id)""",
)

table(
    "section_instructor",
    """
  section_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  assigned_at DATETIME(6) NOT NULL,
  assigned_by BIGINT UNSIGNED NULL,
  PRIMARY KEY (section_id, user_id),
  KEY ix_section_instructor_user (user_id),
  CONSTRAINT fk_section_instructor_section FOREIGN KEY (section_id) REFERENCES section (id)"""
    + _user_fk("section_instructor", "user_id")
    + _user_fk("section_instructor", "assigned_by"),
)

table(
    "reporting_unit",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  unit_kind ENUM('section','group') NOT NULL,
  section_id BIGINT UNSIGNED NULL,
  section_group_id BIGINT UNSIGNED NULL,
  course_id BIGINT UNSIGNED NOT NULL,
  term_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_reporting_unit_section (section_id),
  UNIQUE KEY uq_reporting_unit_group (section_group_id),
  UNIQUE KEY uq_reporting_unit_id_course (id, course_id),
  KEY ix_reporting_unit_term_course (term_id, course_id),
  CONSTRAINT fk_reporting_unit_section FOREIGN KEY (section_id, course_id, term_id)
    REFERENCES section (id, course_id, term_id),
  CONSTRAINT fk_reporting_unit_group FOREIGN KEY (section_group_id, course_id, term_id)
    REFERENCES section_group (id, course_id, term_id),
  CONSTRAINT ck_reporting_unit_kind CHECK (
    (unit_kind = 'section' AND section_id IS NOT NULL AND section_group_id IS NULL)
    OR (unit_kind = 'group' AND section_group_id IS NOT NULL AND section_id IS NULL))""",
)

# --- 5.6 Evidence ----------------------------------------------------------------------
table(
    "instrument",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  course_id BIGINT UNSIGNED NOT NULL,
  source ENUM('canvas','external') NOT NULL,
  external_id VARCHAR(64) NULL,
  user_key VARCHAR(100) NULL,
  identity_key VARCHAR(180) AS (CASE source
      WHEN 'canvas' THEN CONCAT('canvas:', external_id)
      WHEN 'external' THEN CONCAT('user:', user_key) END) STORED NOT NULL,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_instrument_identity (reporting_unit_id, identity_key),
  UNIQUE KEY uq_instrument_id_unit_course (id, reporting_unit_id, course_id),
  UNIQUE KEY uq_instrument_id_unit (id, reporting_unit_id),
  CONSTRAINT fk_instrument_unit_course FOREIGN KEY (reporting_unit_id, course_id)
    REFERENCES reporting_unit (id, course_id),
  CONSTRAINT ck_instrument_one_key CHECK (
    (source = 'canvas' AND external_id IS NOT NULL AND user_key IS NULL)
    OR (source = 'external' AND user_key IS NOT NULL AND external_id IS NULL)),
  CONSTRAINT ck_instrument_key_not_blank CHECK (
    CHAR_LENGTH(TRIM(COALESCE(external_id, user_key))) > 0)""",
)

table(
    "instrument_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  instrument_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,
  revision_no BIGINT UNSIGNED NOT NULL,
  evidence_type ENUM('direct','indirect') NOT NULL,
  selection_mode ENUM('total','items') NOT NULL,
  group_graded BOOL NOT NULL,
  name VARCHAR(200) NOT NULL,
  instrument_type ENUM('exam','quiz','assignment','project','rubric','other') NOT NULL,
  assessment_date DATE NULL,
  max_score DECIMAL(14,6) NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_instrument_version (instrument_id, version_no),
  CONSTRAINT fk_instrument_version_instrument FOREIGN KEY (instrument_id)
    REFERENCES instrument (id)"""
    + _rev_fk("instrument_version"),
)

table(
    "component",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  instrument_id BIGINT UNSIGNED NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  course_id BIGINT UNSIGNED NOT NULL,
  component_key VARCHAR(100) NOT NULL,
  level ENUM('total','item') NOT NULL,
  component_type ENUM('score','question','rubric_total','rubric_criterion') NOT NULL,
  title VARCHAR(200) NOT NULL,
  retired_at DATETIME(6) NULL,
  replaces_component_id BIGINT UNSIGNED NULL,
  current_key VARCHAR(100) AS (IF(retired_at IS NULL, component_key, NULL)) STORED,
  PRIMARY KEY (id),
  UNIQUE KEY uq_component_current_key (instrument_id, current_key),
  UNIQUE KEY uq_component_replaces (replaces_component_id),
  UNIQUE KEY uq_component_id_course (id, course_id),
  UNIQUE KEY uq_component_id_unit (id, reporting_unit_id),
  UNIQUE KEY uq_component_id_instrument_unit (id, instrument_id, reporting_unit_id),
  UNIQUE KEY uq_component_id_instrument_key (id, instrument_id, component_key),
  CONSTRAINT fk_component_instrument FOREIGN KEY (instrument_id, reporting_unit_id, course_id)
    REFERENCES instrument (id, reporting_unit_id, course_id),
  CONSTRAINT fk_component_replaces FOREIGN KEY (replaces_component_id, instrument_id, component_key)
    REFERENCES component (id, instrument_id, component_key)""",
)

table(
    "eligibility_declaration",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,
  revision_no BIGINT UNSIGNED NOT NULL,
  basis ENUM('counted_gradebook','declared') NOT NULL,
  eligible_count SMALLINT UNSIGNED NOT NULL,
  declared_by BIGINT UNSIGNED NOT NULL,
  declared_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_eligibility_declaration (reporting_unit_id, version_no),
  UNIQUE KEY uq_eligibility_declaration_id_unit (id, reporting_unit_id),
  CONSTRAINT fk_eligibility_declaration_unit FOREIGN KEY (reporting_unit_id)
    REFERENCES reporting_unit (id),
  CONSTRAINT ck_eligibility_declaration_min5 CHECK (eligible_count >= 5)"""
    + _rev_fk("eligibility_declaration")
    + _user_fk("eligibility_declaration", "declared_by"),
)

table(
    "evidence_submission",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  instrument_id BIGINT UNSIGNED NOT NULL,
  revision_no BIGINT UNSIGNED NOT NULL,
  file_format ENUM('canvas_gradebook','canvas_classic_quiz','canvas_new_quiz','canvas_rubric',
                   'standard_csv','manual') NOT NULL,
  payload_schema_version SMALLINT UNSIGNED NOT NULL,
  fingerprint BINARY(32) NOT NULL,
  classification ENUM('new','score_revision','definition_revision','eligibility_correction',
                      'new_administration','combined') NOT NULL,
  attempt_policy ENUM('keep_highest','keep_latest','average','none') NULL,
  declined_items JSON NOT NULL,
  eligibility_declaration_id BIGINT UNSIGNED NOT NULL,
  single_section_attested BOOL NOT NULL DEFAULT FALSE,
  submitted_by BIGINT UNSIGNED NOT NULL,
  submitted_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  KEY ix_evidence_submission_latest (instrument_id, id DESC),
  KEY ix_evidence_submission_unit (reporting_unit_id),
  UNIQUE KEY uq_evidence_submission_id_instrument_unit (id, instrument_id, reporting_unit_id),
  CONSTRAINT fk_evidence_submission_instrument FOREIGN KEY (instrument_id, reporting_unit_id)
    REFERENCES instrument (id, reporting_unit_id),
  CONSTRAINT fk_evidence_submission_declaration FOREIGN KEY (eligibility_declaration_id,
    reporting_unit_id) REFERENCES eligibility_declaration (id, reporting_unit_id)"""
    + _rev_fk("evidence_submission")
    + _user_fk("evidence_submission", "submitted_by"),
)

table(
    "evidence_dataset",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  component_id BIGINT UNSIGNED NOT NULL,
  instrument_id BIGINT UNSIGNED NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  administration_no SMALLINT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_evidence_dataset (component_id, administration_no),
  UNIQUE KEY uq_evidence_dataset_id_instrument_unit (id, instrument_id, reporting_unit_id),
  KEY ix_evidence_dataset_unit (reporting_unit_id),
  CONSTRAINT fk_evidence_dataset_component FOREIGN KEY (component_id, instrument_id,
    reporting_unit_id) REFERENCES component (id, instrument_id, reporting_unit_id)""",
)

table(
    "evidence_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  dataset_id BIGINT UNSIGNED NOT NULL,
  instrument_id BIGINT UNSIGNED NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,
  revision_no BIGINT UNSIGNED NOT NULL,
  submission_id BIGINT UNSIGNED NOT NULL,
  max_score DECIMAL(14,6) NOT NULL,
  min_score DECIMAL(14,6) NOT NULL DEFAULT 0,
  n_valid INT UNSIGNED NOT NULL,
  capped_count INT UNSIGNED NOT NULL,
  floored_count INT UNSIGNED NOT NULL,
  rules_version VARCHAR(20) NOT NULL,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_evidence_version (dataset_id, version_no),
  KEY ix_evidence_version_unit (reporting_unit_id),
  CONSTRAINT fk_evidence_version_dataset FOREIGN KEY (dataset_id, instrument_id, reporting_unit_id)
    REFERENCES evidence_dataset (id, instrument_id, reporting_unit_id),
  CONSTRAINT fk_evidence_version_submission FOREIGN KEY (submission_id, instrument_id,
    reporting_unit_id) REFERENCES evidence_submission (id, instrument_id, reporting_unit_id),
  CONSTRAINT ck_evidence_version_range CHECK (max_score > min_score),
  CONSTRAINT ck_evidence_version_max_positive CHECK (max_score > 0)"""
    + _rev_fk("evidence_version"),
)

table(
    "score_frequency",
    """
  evidence_version_id BIGINT UNSIGNED NOT NULL,
  raw_score DECIMAL(14,6) NOT NULL,
  obs_count INT UNSIGNED NOT NULL,
  PRIMARY KEY (evidence_version_id, raw_score),
  CONSTRAINT fk_score_frequency_version FOREIGN KEY (evidence_version_id)
    REFERENCES evidence_version (id) ON DELETE CASCADE,
  CONSTRAINT ck_score_frequency_positive CHECK (obs_count > 0)""",
)

table(
    "exclusion_count",
    """
  evidence_version_id BIGINT UNSIGNED NOT NULL,
  reason ENUM('test_student','withdrawn','excused','missing','ungraded','no_score',
              'non_numeric') NOT NULL,
  obs_count INT UNSIGNED NOT NULL,
  PRIMARY KEY (evidence_version_id, reason),
  CONSTRAINT fk_exclusion_count_version FOREIGN KEY (evidence_version_id)
    REFERENCES evidence_version (id) ON DELETE CASCADE,
  CONSTRAINT ck_exclusion_count_positive CHECK (obs_count > 0)""",
)

table(
    "withheld_record",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  reason ENUM('fewer_than_5','purged_after_correction') NOT NULL,
  instrument_names JSON NOT NULL,
  recorded_by BIGINT UNSIGNED NOT NULL,
  recorded_at DATETIME(6) NOT NULL,
  purge_id BINARY(16) NULL,
  PRIMARY KEY (id),
  KEY ix_withheld_record_unit (reporting_unit_id),
  CONSTRAINT fk_withheld_record_unit FOREIGN KEY (reporting_unit_id)
    REFERENCES reporting_unit (id)"""
    + _user_fk("withheld_record", "recorded_by"),
)

table(
    "purge_hold",
    """
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  purge_id BINARY(16) NOT NULL,
  ledger_sequence BIGINT UNSIGNED NOT NULL,
  requested_by BIGINT UNSIGNED NOT NULL,
  requested_at DATETIME(6) NOT NULL,
  PRIMARY KEY (reporting_unit_id),
  UNIQUE KEY uq_purge_hold_purge (purge_id),
  CONSTRAINT fk_purge_hold_unit FOREIGN KEY (reporting_unit_id) REFERENCES reporting_unit (id)"""
    + _user_fk("purge_hold", "requested_by"),
)

table(
    "purges_applied",
    """
  purge_id BINARY(16) NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  ledger_sequence BIGINT UNSIGNED NOT NULL,
  applied_at DATETIME(6) NOT NULL,
  PRIMARY KEY (purge_id),
  UNIQUE KEY uq_purges_applied_sequence (ledger_sequence),
  CONSTRAINT fk_purges_applied_unit FOREIGN KEY (reporting_unit_id) REFERENCES reporting_unit (id)""",
)

table(
    "purge_guard",
    """
  connection_id BIGINT UNSIGNED NOT NULL,
  purge_id BINARY(16) NOT NULL,
  PRIMARY KEY (connection_id)""",
)

# --- 5.7 Mapping -------------------------------------------------------------------------
table(
    "component_clo_mapping",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  component_id BIGINT UNSIGNED NOT NULL,
  clo_id BIGINT UNSIGNED NOT NULL,
  course_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_component_clo_mapping (component_id, clo_id),
  KEY ix_component_clo_mapping_clo (clo_id),
  CONSTRAINT fk_component_clo_mapping_component FOREIGN KEY (component_id, course_id)
    REFERENCES component (id, course_id),
  CONSTRAINT fk_component_clo_mapping_clo FOREIGN KEY (clo_id, course_id)
    REFERENCES clo (id, course_id)""",
)

table(
    "component_clo_mapping_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  mapping_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,
  revision_no BIGINT UNSIGNED NOT NULL,
  active BOOL NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_component_clo_mapping_version (mapping_id, version_no),
  CONSTRAINT fk_component_clo_mapping_version_mapping FOREIGN KEY (mapping_id)
    REFERENCES component_clo_mapping (id)"""
    + _rev_fk("component_clo_mapping_version"),
)

# --- 5.8 Workflow --------------------------------------------------------------------------
table(
    "unit_assessment",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  cycle_no SMALLINT UNSIGNED NOT NULL,
  status ENUM('not_started','in_progress','submitted','returned','finalized','not_required')
    NOT NULL DEFAULT 'not_started',
  responsible_instructor_id BIGINT UNSIGNED NULL,
  status_reason TEXT NULL,
  submitted_by BIGINT UNSIGNED NULL,
  submitted_at DATETIME(6) NULL,
  finalized_by BIGINT UNSIGNED NULL,
  finalized_at DATETIME(6) NULL,
  finalized_revision_no BIGINT UNSIGNED NULL,
  reopened_by BIGINT UNSIGNED NULL,
  reopened_at DATETIME(6) NULL,
  reopen_reason TEXT NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_unit_assessment_cycle (reporting_unit_id, cycle_no),
  KEY ix_unit_assessment_status (reporting_unit_id, status, cycle_no DESC),
  CONSTRAINT fk_unit_assessment_unit FOREIGN KEY (reporting_unit_id) REFERENCES reporting_unit (id),
  CONSTRAINT ck_unit_assessment_finalized CHECK (
    (status = 'finalized') = (finalized_revision_no IS NOT NULL))"""
    + _rev_fk("unit_assessment", "finalized_revision_no")
    + _user_fk("unit_assessment", "responsible_instructor_id")
    + _user_fk("unit_assessment", "submitted_by")
    + _user_fk("unit_assessment", "finalized_by")
    + _user_fk("unit_assessment", "reopened_by"),
)

table(
    "assessment_event",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  unit_assessment_id BIGINT UNSIGNED NOT NULL,
  event_kind ENUM('transition','reassignment') NOT NULL,
  from_status ENUM('not_started','in_progress','submitted','returned','finalized','not_required')
    NOT NULL,
  to_status ENUM('not_started','in_progress','submitted','returned','finalized','not_required')
    NOT NULL,
  actor_id BIGINT UNSIGNED NOT NULL,
  occurred_at DATETIME(6) NOT NULL,
  comment TEXT NULL,
  PRIMARY KEY (id),
  KEY ix_assessment_event_unit (unit_assessment_id, occurred_at),
  CONSTRAINT fk_assessment_event_unit_assessment FOREIGN KEY (unit_assessment_id)
    REFERENCES unit_assessment (id)"""
    + _user_fk("assessment_event", "actor_id"),
)

# --- 5.9 Settings and methodology ------------------------------------------------------------
table(
    "methodology_version",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code VARCHAR(20) NOT NULL,
  approved_by_decision VARCHAR(10) NOT NULL,"""
    + _eff("methodology_version", nullable=True)
    + """,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_methodology_version_code (code)"""
    + _eff_fk("methodology_version"),
)

table(
    "setting_value",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  setting_key ENUM('mean_target','observation_threshold','percentage_target',
                   'diagnostic_difference_threshold','low_n_threshold',
                   'instrument_share_threshold','course_share_threshold') NOT NULL,
  scope_type ENUM('institution','program','plo','clo') NOT NULL,
  program_id BIGINT UNSIGNED NULL,
  plo_id BIGINT UNSIGNED NULL,
  clo_id BIGINT UNSIGNED NULL,
  scope_key VARCHAR(40) AS (CONCAT(scope_type, ':', COALESCE(program_id, plo_id, clo_id, 0))) STORED,
  version_no INT UNSIGNED NOT NULL,"""
    + _eff("setting_value", nullable=True)
    + """,
  revision_no BIGINT UNSIGNED NOT NULL,
  value DECIMAL(9,4) NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_setting_value (setting_key, scope_key, version_no),
  KEY ix_setting_value_eff (setting_key, scope_key, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_setting_value_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT fk_setting_value_plo FOREIGN KEY (plo_id) REFERENCES plo (id),
  CONSTRAINT fk_setting_value_clo FOREIGN KEY (clo_id) REFERENCES clo (id),
  CONSTRAINT ck_setting_value_scope CHECK (
    (scope_type = 'institution' AND program_id IS NULL AND plo_id IS NULL AND clo_id IS NULL)
    OR (scope_type = 'program' AND program_id IS NOT NULL AND plo_id IS NULL AND clo_id IS NULL)
    OR (scope_type = 'plo' AND plo_id IS NOT NULL AND program_id IS NULL AND clo_id IS NULL)
    OR (scope_type = 'clo' AND clo_id IS NOT NULL AND program_id IS NULL AND plo_id IS NULL)),
  CONSTRAINT ck_setting_value_institution_only CHECK (
    setting_key NOT IN ('diagnostic_difference_threshold','low_n_threshold',
                        'instrument_share_threshold','course_share_threshold')
    OR scope_type = 'institution'),
  CONSTRAINT ck_setting_value_range CHECK (
    value IS NULL
    OR (setting_key IN ('mean_target','observation_threshold','diagnostic_difference_threshold')
        AND value BETWEEN 0 AND 5)
    OR (setting_key IN ('percentage_target','instrument_share_threshold','course_share_threshold')
        AND value BETWEEN 0 AND 100)
    OR (setting_key = 'low_n_threshold' AND value >= 1))"""
    + _eff_fk("setting_value")
    + _rev_fk("setting_value"),
)

table(
    "category_set",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_id BIGINT UNSIGNED NOT NULL,
  version_no INT UNSIGNED NOT NULL,"""
    + _eff("category_set")
    + """,
  revision_no BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_category_set (program_id, version_no),
  KEY ix_category_set_eff (program_id, effective_from_seq DESC, version_no DESC),
  CONSTRAINT fk_category_set_program FOREIGN KEY (program_id) REFERENCES program (id)"""
    + _eff_fk("category_set")
    + _rev_fk("category_set"),
)

table(
    "performance_category",
    """
  category_set_id BIGINT UNSIGNED NOT NULL,
  ordinal TINYINT UNSIGNED NOT NULL,
  label VARCHAR(40) NOT NULL,
  lower_bound DECIMAL(9,4) NOT NULL,
  PRIMARY KEY (category_set_id, ordinal),
  UNIQUE KEY uq_performance_category_bound (category_set_id, lower_bound),
  CONSTRAINT fk_performance_category_set FOREIGN KEY (category_set_id) REFERENCES category_set (id),
  CONSTRAINT ck_performance_category_bound CHECK (lower_bound BETWEEN 0 AND 5)""",
)

# --- 5.10 Reports and findings ---------------------------------------------------------------
table(
    "program_report_snapshot",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  program_id BIGINT UNSIGNED NOT NULL,
  period_id BIGINT UNSIGNED NOT NULL,
  methodology_version_id BIGINT UNSIGNED NOT NULL,
  finalized_by BIGINT UNSIGNED NOT NULL,
  finalized_at DATETIME(6) NOT NULL,
  report_model JSON NOT NULL,
  manifest JSON NOT NULL,
  content_sha256 BINARY(32) NOT NULL,
  reissue_of_finalized_at DATETIME(6) NULL,
  reissue_note VARCHAR(200) NULL,
  PRIMARY KEY (id),
  KEY ix_program_report_snapshot (program_id, period_id, finalized_at),
  CONSTRAINT fk_program_report_snapshot_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT fk_program_report_snapshot_period FOREIGN KEY (period_id) REFERENCES period (id),
  CONSTRAINT fk_program_report_snapshot_methodology FOREIGN KEY (methodology_version_id)
    REFERENCES methodology_version (id)"""
    + _user_fk("program_report_snapshot", "finalized_by"),
)

table(
    "snapshot_reporting_unit",
    """
  snapshot_id BIGINT UNSIGNED NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (snapshot_id, reporting_unit_id),
  KEY ix_snapshot_reporting_unit_unit (reporting_unit_id),
  CONSTRAINT fk_snapshot_reporting_unit_snapshot FOREIGN KEY (snapshot_id)
    REFERENCES program_report_snapshot (id) ON DELETE CASCADE,
  CONSTRAINT fk_snapshot_reporting_unit_unit FOREIGN KEY (reporting_unit_id)
    REFERENCES reporting_unit (id)""",
)

table(
    "finding",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  author_id BIGINT UNSIGNED NOT NULL,
  finding_level ENUM('section_clo','course','clo','plo','program') NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NULL,
  course_id BIGINT UNSIGNED NULL,
  clo_id BIGINT UNSIGNED NULL,
  plo_id BIGINT UNSIGNED NULL,
  program_id BIGINT UNSIGNED NULL,
  term_id BIGINT UNSIGNED NULL,
  period_id BIGINT UNSIGNED NULL,
  snapshot_id BIGINT UNSIGNED NULL,
  as_of_revision_no BIGINT UNSIGNED NOT NULL,
  result_status ENUM('preliminary','finalized') NOT NULL,
  body TEXT NOT NULL,
  needs_review BOOL NOT NULL DEFAULT FALSE,
  created_at DATETIME(6) NOT NULL,
  updated_at DATETIME(6) NOT NULL,
  row_version INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  KEY ix_finding_unit (reporting_unit_id),
  KEY ix_finding_course (course_id),
  KEY ix_finding_clo (clo_id),
  KEY ix_finding_plo (plo_id),
  KEY ix_finding_program (program_id),
  KEY ix_finding_term (term_id),
  KEY ix_finding_period (period_id),
  KEY ix_finding_snapshot (snapshot_id),
  CONSTRAINT fk_finding_unit FOREIGN KEY (reporting_unit_id) REFERENCES reporting_unit (id),
  CONSTRAINT fk_finding_course FOREIGN KEY (course_id) REFERENCES course (id),
  CONSTRAINT fk_finding_clo FOREIGN KEY (clo_id) REFERENCES clo (id),
  CONSTRAINT fk_finding_plo FOREIGN KEY (plo_id) REFERENCES plo (id),
  CONSTRAINT fk_finding_program FOREIGN KEY (program_id) REFERENCES program (id),
  CONSTRAINT fk_finding_term FOREIGN KEY (term_id) REFERENCES term (id),
  CONSTRAINT fk_finding_period FOREIGN KEY (period_id) REFERENCES period (id),
  CONSTRAINT fk_finding_snapshot FOREIGN KEY (snapshot_id) REFERENCES program_report_snapshot (id)
    ON DELETE RESTRICT,
  CONSTRAINT ck_finding_scope CHECK (
    (finding_level = 'section_clo' AND reporting_unit_id IS NOT NULL AND clo_id IS NOT NULL)
    OR (finding_level = 'course' AND course_id IS NOT NULL)
    OR (finding_level = 'clo' AND clo_id IS NOT NULL)
    OR (finding_level = 'plo' AND plo_id IS NOT NULL)
    OR (finding_level = 'program' AND program_id IS NOT NULL))"""
    + _rev_fk("finding", "as_of_revision_no")
    + _user_fk("finding", "author_id"),
)

# --- 5.11 Audit ------------------------------------------------------------------------------
table(
    "audit_event",
    """
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  occurred_at DATETIME(6) NOT NULL,
  actor_kind ENUM('user','system','anonymous') NOT NULL,
  actor_user_id BIGINT UNSIGNED NULL,
  auth_method ENUM('local','oidc') NULL,
  action VARCHAR(64) NOT NULL,
  entity_type VARCHAR(64) NOT NULL,
  entity_id VARCHAR(64) NOT NULL,
  reporting_unit_id BIGINT UNSIGNED NULL,
  revision_no BIGINT UNSIGNED NULL,
  previous_values JSON NULL,
  new_values JSON NULL,
  reason TEXT NULL,
  request_id CHAR(36) NOT NULL,
  PRIMARY KEY (id),
  KEY ix_audit_event_entity (entity_type, entity_id, occurred_at),
  KEY ix_audit_event_time (occurred_at),
  KEY ix_audit_event_actor (actor_user_id, occurred_at),
  KEY ix_audit_event_unit (reporting_unit_id),
  CONSTRAINT ck_audit_event_unit_no_reason CHECK (reporting_unit_id IS NULL OR reason IS NULL)""",
)

# Added after both tables exist (course <-> program_course reference each other).
LATE_CONSTRAINTS = [
    """ALTER TABLE course ADD CONSTRAINT fk_course_responsible_program
       FOREIGN KEY (id, responsible_program_id) REFERENCES program_course (course_id, program_id)""",
]

# Tables on which the app account receives SELECT and INSERT only (AC-34.2).
INSERT_ONLY_TABLES = {"audit_event"}
