"""initial schema

Revision ID: 0001
Revises: 
"""

import sqlalchemy as sa
from alembic import op

import app.db.base

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('companies',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('slug', sa.String(length=80), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('website', sa.String(length=300), nullable=False),
    sa.Column('careers_url', sa.String(length=300), nullable=False),
    sa.Column('industry', sa.String(length=80), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('headquarters', sa.String(length=120), nullable=False),
    sa.Column('tech_areas', sa.JSON(), nullable=False),
    sa.Column('typical_roles', sa.JSON(), nullable=False),
    sa.Column('source_url', sa.String(length=300), nullable=False),
    sa.Column('origin', sa.String(length=12), nullable=False),
    sa.Column('verified_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('is_demo', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_companies')),
    sa.UniqueConstraint('slug', name=op.f('uq_companies_slug'))
    )
    with op.batch_alter_table('companies', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_companies_name'), ['name'], unique=False)

    op.create_table('model_cache',
    sa.Column('key', sa.String(length=64), nullable=False),
    sa.Column('task', sa.String(length=40), nullable=False),
    sa.Column('model', sa.String(length=80), nullable=False),
    sa.Column('output', sa.JSON(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_model_cache'))
    )
    op.create_table('skills',
    sa.Column('key', sa.String(length=40), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('category', sa.String(length=30), nullable=False),
    sa.Column('stage', sa.Integer(), nullable=False),
    sa.Column('base_hours', sa.Integer(), nullable=False),
    sa.Column('aliases', sa.JSON(), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_skills')),
    sa.UniqueConstraint('name', name=op.f('uq_skills_name'))
    )
    with op.batch_alter_table('skills', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_skills_category'), ['category'], unique=False)

    op.create_table('system_errors',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('request_id', sa.String(length=32), nullable=False),
    sa.Column('location', sa.String(length=200), nullable=False),
    sa.Column('kind', sa.String(length=80), nullable=False),
    sa.Column('detail', sa.Text(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_system_errors'))
    )
    op.create_table('system_state',
    sa.Column('key', sa.String(length=40), nullable=False),
    sa.Column('value', sa.Integer(), nullable=False),
    sa.Column('updated_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_system_state'))
    )
    op.create_table('users',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('email', sa.String(length=254), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('role', sa.String(length=10), nullable=False),
    sa.Column('resume_consent_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('github_consent_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint("role in ('user','admin')", name=op.f('ck_users_role_valid')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_table('assessment_attempts',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('score', sa.Integer(), nullable=False),
    sa.Column('correct', sa.Integer(), nullable=False),
    sa.Column('total', sa.Integer(), nullable=False),
    sa.Column('assessed_level', sa.Integer(), nullable=False),
    sa.Column('answers', sa.JSON(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('score between 0 and 100', name=op.f('ck_assessment_attempts_score_range')),
    sa.ForeignKeyConstraint(['skill_key'], ['skills.key'], name=op.f('fk_assessment_attempts_skill_key_skills')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_assessment_attempts_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_assessment_attempts'))
    )
    with op.batch_alter_table('assessment_attempts', schema=None) as batch_op:
        batch_op.create_index('ix_assessment_attempts_user_skill', ['user_id', 'skill_key', 'created_at'], unique=False)

    op.create_table('auth_sessions',
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('expires_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_auth_sessions_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_hash', name=op.f('pk_auth_sessions'))
    )
    with op.batch_alter_table('auth_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_auth_sessions_expires_at'), ['expires_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_auth_sessions_user_id'), ['user_id'], unique=False)

    op.create_table('candidate_preferences',
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('country', sa.String(length=2), nullable=False),
    sa.Column('cities', sa.JSON(), nullable=False),
    sa.Column('work_countries', sa.JSON(), nullable=False),
    sa.Column('arrangements', sa.JSON(), nullable=False),
    sa.Column('salary_min', sa.Double(), nullable=True),
    sa.Column('salary_currency', sa.String(length=3), nullable=False),
    sa.Column('minutes_per_day', sa.Integer(), nullable=False),
    sa.Column('study_days', sa.JSON(), nullable=False),
    sa.Column('preferred_time', sa.String(length=12), nullable=False),
    sa.Column('revision_day', sa.Integer(), nullable=True),
    sa.Column('target_date', sa.Date(), nullable=True),
    sa.Column('blocked_dates', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_candidate_preferences_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_candidate_preferences'))
    )
    op.create_table('candidate_profiles',
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('experience_category', sa.String(length=20), nullable=False),
    sa.Column('years_total', sa.Double(), nullable=False),
    sa.Column('years_relevant', sa.Double(), nullable=False),
    sa.Column('current_field', sa.String(length=80), nullable=False),
    sa.Column('github_url', sa.String(length=300), nullable=False),
    sa.Column('portfolio_url', sa.String(length=300), nullable=False),
    sa.Column('linkedin_url', sa.String(length=300), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.Column('matched_revision', sa.Integer(), nullable=False),
    sa.Column('matched_jobs_revision', sa.Integer(), nullable=False),
    sa.Column('updated_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('years_relevant >= 0 and years_relevant <= years_total', name=op.f('ck_candidate_profiles_years_relevant_range')),
    sa.CheckConstraint('years_total >= 0 and years_total <= 60', name=op.f('ck_candidate_profiles_years_total_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_candidate_profiles_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_candidate_profiles'))
    )
    op.create_table('candidate_skills',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('claimed_level', sa.Integer(), nullable=False),
    sa.Column('assessed_level', sa.Integer(), nullable=True),
    sa.Column('assessed_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.CheckConstraint('assessed_level is null or assessed_level between 0 and 4', name=op.f('ck_candidate_skills_assessed_range')),
    sa.CheckConstraint('claimed_level between 1 and 4', name=op.f('ck_candidate_skills_claimed_range')),
    sa.ForeignKeyConstraint(['skill_key'], ['skills.key'], name=op.f('fk_candidate_skills_skill_key_skills')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_candidate_skills_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_candidate_skills')),
    sa.UniqueConstraint('user_id', 'skill_key', name=op.f('uq_candidate_skills_user_id_skill_key'))
    )
    with op.batch_alter_table('candidate_skills', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_candidate_skills_skill_key'), ['skill_key'], unique=False)
        batch_op.create_index(batch_op.f('ix_candidate_skills_user_id'), ['user_id'], unique=False)

    op.create_table('company_categories',
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('category', sa.String(length=30), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_company_categories_company_id_companies'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('company_id', 'category', name=op.f('pk_company_categories'))
    )
    with op.batch_alter_table('company_categories', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_company_categories_category'), ['category'], unique=False)

    op.create_table('company_research',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('stage', sa.String(length=40), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('summary', sa.Text(), nullable=False),
    sa.Column('applies_to', sa.String(length=160), nullable=False),
    sa.Column('source_url', sa.String(length=300), nullable=False),
    sa.Column('verified_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_company_research_company_id_companies'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_company_research'))
    )
    with op.batch_alter_table('company_research', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_company_research_company_id'), ['company_id'], unique=False)

    op.create_table('curriculum_plans',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('role_key', sa.String(length=40), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=False),
    sa.Column('basis', sa.JSON(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_curriculum_plans_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_curriculum_plans')),
    sa.UniqueConstraint('user_id', 'version', name=op.f('uq_curriculum_plans_user_id_version'))
    )
    with op.batch_alter_table('curriculum_plans', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_curriculum_plans_user_id'), ['user_id'], unique=False)

    op.create_table('experiences',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('organisation', sa.String(length=120), nullable=False),
    sa.Column('months', sa.Integer(), nullable=False),
    sa.Column('relevant', sa.Boolean(), nullable=False),
    sa.Column('production', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_experiences_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_experiences'))
    )
    with op.batch_alter_table('experiences', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_experiences_user_id'), ['user_id'], unique=False)

    op.create_table('job_alerts',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('filters', sa.JSON(), nullable=False),
    sa.Column('min_score', sa.Integer(), nullable=False),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.Column('checked_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_job_alerts_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_alerts'))
    )
    with op.batch_alter_table('job_alerts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_job_alerts_user_id'), ['user_id'], unique=False)

    op.create_table('job_sources',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('provider', sa.String(length=30), nullable=False),
    sa.Column('board', sa.String(length=120), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=True),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.Column('interval_hours', sa.Integer(), nullable=False),
    sa.Column('last_attempt_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('last_success_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('last_error', sa.String(length=400), nullable=False),
    sa.Column('consecutive_failures', sa.Integer(), nullable=False),
    sa.Column('locked_until', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_job_sources_company_id_companies'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_sources')),
    sa.UniqueConstraint('provider', 'board', name=op.f('uq_job_sources_provider_board'))
    )
    op.create_table('learning_resources',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('url', sa.String(length=400), nullable=False),
    sa.Column('publisher', sa.String(length=80), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('last_checked_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('last_check_status', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['skill_key'], ['skills.key'], name=op.f('fk_learning_resources_skill_key_skills'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_resources')),
    sa.UniqueConstraint('skill_key', 'url', name=op.f('uq_learning_resources_skill_key_url'))
    )
    with op.batch_alter_table('learning_resources', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_learning_resources_skill_key'), ['skill_key'], unique=False)

    op.create_table('lesson_progress',
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('lesson_key', sa.String(length=80), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('notes', sa.Text(), nullable=False),
    sa.Column('link', sa.String(length=300), nullable=False),
    sa.Column('completed_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_lesson_progress_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'lesson_key', name=op.f('pk_lesson_progress'))
    )
    op.create_table('model_calls',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=True),
    sa.Column('task', sa.String(length=40), nullable=False),
    sa.Column('prompt_version', sa.String(length=20), nullable=False),
    sa.Column('provider', sa.String(length=120), nullable=False),
    sa.Column('model', sa.String(length=80), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('is_fallback', sa.Boolean(), nullable=False),
    sa.Column('attempt', sa.Integer(), nullable=False),
    sa.Column('input_tokens', sa.Integer(), nullable=False),
    sa.Column('output_tokens', sa.Integer(), nullable=False),
    sa.Column('estimated_cost_usd', sa.Double(), nullable=False),
    sa.Column('latency_ms', sa.Integer(), nullable=False),
    sa.Column('error', sa.String(length=400), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_model_calls_user_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_model_calls'))
    )
    with op.batch_alter_table('model_calls', schema=None) as batch_op:
        batch_op.create_index('ix_model_calls_created_at', ['created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_model_calls_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_model_calls_task'), ['task'], unique=False)
        batch_op.create_index(batch_op.f('ix_model_calls_user_id'), ['user_id'], unique=False)

    op.create_table('notifications',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('body', sa.String(length=400), nullable=False),
    sa.Column('link', sa.String(length=200), nullable=False),
    sa.Column('dedupe_key', sa.String(length=120), nullable=False),
    sa.Column('read_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_notifications_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notifications')),
    sa.UniqueConstraint('user_id', 'dedupe_key', name=op.f('uq_notifications_user_id_dedupe_key'))
    )
    with op.batch_alter_table('notifications', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_notifications_user_id'), ['user_id'], unique=False)

    op.create_table('planner_tasks',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('minutes', sa.Integer(), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('lesson_key', sa.String(length=80), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('first_planned_for', sa.Date(), nullable=False),
    sa.Column('completed_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_planner_tasks_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_planner_tasks'))
    )
    with op.batch_alter_table('planner_tasks', schema=None) as batch_op:
        batch_op.create_index('ix_planner_tasks_user_day', ['user_id', 'day'], unique=False)

    op.create_table('product_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=True),
    sa.Column('name', sa.String(length=40), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_product_events_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_product_events'))
    )
    with op.batch_alter_table('product_events', schema=None) as batch_op:
        batch_op.create_index('ix_product_events_name_created', ['name', 'created_at'], unique=False)
        batch_op.create_index('ix_product_events_user_created', ['user_id', 'created_at'], unique=False)

    op.create_table('projects',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('url', sa.String(length=300), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('skills', sa.JSON(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_projects_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_projects'))
    )
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_projects_user_id'), ['user_id'], unique=False)

    op.create_table('saved_companies',
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_saved_companies_company_id_companies'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_saved_companies_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'company_id', name=op.f('pk_saved_companies'))
    )
    op.create_table('skill_prerequisites',
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('requires_key', sa.String(length=40), nullable=False),
    sa.ForeignKeyConstraint(['requires_key'], ['skills.key'], name=op.f('fk_skill_prerequisites_requires_key_skills'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['skill_key'], ['skills.key'], name=op.f('fk_skill_prerequisites_skill_key_skills'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('skill_key', 'requires_key', name=op.f('pk_skill_prerequisites'))
    )
    op.create_table('target_roles',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('role_key', sa.String(length=40), nullable=False),
    sa.Column('is_primary', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_target_roles_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_target_roles')),
    sa.UniqueConstraint('user_id', 'role_key', name=op.f('uq_target_roles_user_id_role_key'))
    )
    with op.batch_alter_table('target_roles', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_target_roles_user_id'), ['user_id'], unique=False)

    op.create_table('uploaded_documents',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('filename', sa.String(length=160), nullable=False),
    sa.Column('media_type', sa.String(length=100), nullable=False),
    sa.Column('size_bytes', sa.Integer(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('storage_key', sa.String(length=80), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('extraction', sa.JSON(), nullable=False),
    sa.Column('confirmed_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_uploaded_documents_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_uploaded_documents')),
    sa.UniqueConstraint('user_id', 'sha256', name=op.f('uq_uploaded_documents_user_id_sha256'))
    )
    with op.batch_alter_table('uploaded_documents', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_uploaded_documents_user_id'), ['user_id'], unique=False)

    op.create_table('curriculum_modules',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('plan_id', sa.String(length=32), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('phase', sa.Integer(), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('track', sa.String(length=10), nullable=False),
    sa.Column('priority', sa.Double(), nullable=False),
    sa.Column('target_level', sa.Integer(), nullable=False),
    sa.Column('hours_low', sa.Double(), nullable=False),
    sa.Column('hours_high', sa.Double(), nullable=False),
    sa.Column('why', sa.Text(), nullable=False),
    sa.Column('companies', sa.JSON(), nullable=False),
    sa.Column('needs_revision', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['plan_id'], ['curriculum_plans.id'], name=op.f('fk_curriculum_modules_plan_id_curriculum_plans'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['skill_key'], ['skills.key'], name=op.f('fk_curriculum_modules_skill_key_skills')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_curriculum_modules'))
    )
    with op.batch_alter_table('curriculum_modules', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_curriculum_modules_plan_id'), ['plan_id'], unique=False)

    op.create_table('job_listings',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('external_id', sa.String(length=120), nullable=False),
    sa.Column('fingerprint', sa.String(length=64), nullable=False),
    sa.Column('duplicate_of_id', sa.String(length=32), nullable=True),
    sa.Column('title', sa.String(length=300), nullable=False),
    sa.Column('role_key', sa.String(length=40), nullable=False),
    sa.Column('seniority', sa.String(length=12), nullable=False),
    sa.Column('location_text', sa.String(length=300), nullable=False),
    sa.Column('arrangement', sa.String(length=12), nullable=False),
    sa.Column('employment_type', sa.String(length=40), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('description_is_partial', sa.Boolean(), nullable=False),
    sa.Column('min_years', sa.Double(), nullable=True),
    sa.Column('max_years', sa.Double(), nullable=True),
    sa.Column('sponsorship', sa.String(length=16), nullable=True),
    sa.Column('authorisation_note', sa.String(length=400), nullable=False),
    sa.Column('salary_min', sa.Double(), nullable=True),
    sa.Column('salary_max', sa.Double(), nullable=True),
    sa.Column('salary_currency', sa.String(length=3), nullable=False),
    sa.Column('salary_period', sa.String(length=10), nullable=False),
    sa.Column('salary_kind', sa.String(length=20), nullable=False),
    sa.Column('apply_url', sa.String(length=600), nullable=False),
    sa.Column('source_url', sa.String(length=600), nullable=False),
    sa.Column('published_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('deadline_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('first_seen_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('retrieved_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('verified_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('expired_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.Column('is_demo', sa.Boolean(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_job_listings_company_id_companies')),
    sa.ForeignKeyConstraint(['duplicate_of_id'], ['job_listings.id'], name=op.f('fk_job_listings_duplicate_of_id_job_listings'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['source_id'], ['job_sources.id'], name=op.f('fk_job_listings_source_id_job_sources'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_listings')),
    sa.UniqueConstraint('source_id', 'external_id', name=op.f('uq_job_listings_source_id_external_id'))
    )
    with op.batch_alter_table('job_listings', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_job_listings_arrangement'), ['arrangement'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_company_id'), ['company_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_duplicate_of_id'), ['duplicate_of_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_expired_at'), ['expired_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_fingerprint'), ['fingerprint'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_first_seen_at'), ['first_seen_at'], unique=False)
        batch_op.create_index('ix_job_listings_open', ['expired_at', 'duplicate_of_id', 'role_key'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_role_key'), ['role_key'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_source_id'), ['source_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_listings_verified_at'), ['verified_at'], unique=False)

    op.create_table('job_sync_runs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('started_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('finished_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('fetched', sa.Integer(), nullable=False),
    sa.Column('created', sa.Integer(), nullable=False),
    sa.Column('updated', sa.Integer(), nullable=False),
    sa.Column('unchanged', sa.Integer(), nullable=False),
    sa.Column('expired', sa.Integer(), nullable=False),
    sa.Column('duplicates', sa.Integer(), nullable=False),
    sa.Column('out_of_scope', sa.Integer(), nullable=False),
    sa.Column('error', sa.String(length=400), nullable=False),
    sa.ForeignKeyConstraint(['source_id'], ['job_sources.id'], name=op.f('fk_job_sync_runs_source_id_job_sources'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_sync_runs'))
    )
    with op.batch_alter_table('job_sync_runs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_job_sync_runs_source_id'), ['source_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_sync_runs_started_at'), ['started_at'], unique=False)

    op.create_table('skill_evidence',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('candidate_skill_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('detail', sa.String(length=400), nullable=False),
    sa.Column('reference', sa.String(length=300), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['candidate_skill_id'], ['candidate_skills.id'], name=op.f('fk_skill_evidence_candidate_skill_id_candidate_skills'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_skill_evidence'))
    )
    with op.batch_alter_table('skill_evidence', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_skill_evidence_candidate_skill_id'), ['candidate_skill_id'], unique=False)

    op.create_table('applications',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('job_id', sa.String(length=32), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('notes', sa.Text(), nullable=False),
    sa.Column('updated_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_applications_job_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_applications_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_applications')),
    sa.UniqueConstraint('user_id', 'job_id', name=op.f('uq_applications_user_id_job_id'))
    )
    with op.batch_alter_table('applications', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_applications_user_id'), ['user_id'], unique=False)

    op.create_table('interview_sessions',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('mode', sa.String(length=12), nullable=False),
    sa.Column('stage', sa.String(length=40), nullable=False),
    sa.Column('role_key', sa.String(length=40), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=True),
    sa.Column('job_id', sa.String(length=32), nullable=True),
    sa.Column('difficulty', sa.Integer(), nullable=False),
    sa.Column('duration_minutes', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('started_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.Column('finished_at', app.db.base.UTCDateTime(timezone=True), nullable=True),
    sa.Column('overall_score', sa.Integer(), nullable=True),
    sa.Column('report', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_interview_sessions_company_id_companies'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_interview_sessions_job_id_job_listings'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_interview_sessions_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interview_sessions'))
    )
    with op.batch_alter_table('interview_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_interview_sessions_started_at'), ['started_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_interview_sessions_user_id'), ['user_id'], unique=False)

    op.create_table('job_places',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('job_id', sa.String(length=32), nullable=False),
    sa.Column('country', sa.String(length=2), nullable=False),
    sa.Column('city', sa.String(length=80), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_job_places_job_id_job_listings'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_places'))
    )
    with op.batch_alter_table('job_places', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_job_places_city'), ['city'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_places_country'), ['country'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_places_job_id'), ['job_id'], unique=False)

    op.create_table('job_skill_requirements',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('job_id', sa.String(length=32), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('any_of_group', sa.Integer(), nullable=True),
    sa.Column('evidence', sa.String(length=300), nullable=False),
    sa.CheckConstraint("kind in ('required','preferred')", name=op.f('ck_job_skill_requirements_kind_valid')),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_job_skill_requirements_job_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['skill_key'], ['skills.key'], name=op.f('fk_job_skill_requirements_skill_key_skills')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_skill_requirements')),
    sa.UniqueConstraint('job_id', 'skill_key', name=op.f('uq_job_skill_requirements_job_id_skill_key'))
    )
    with op.batch_alter_table('job_skill_requirements', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_job_skill_requirements_job_id'), ['job_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_job_skill_requirements_skill_key'), ['skill_key'], unique=False)

    op.create_table('lessons',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('module_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('lesson_key', sa.String(length=80), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('minutes', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['module_id'], ['curriculum_modules.id'], name=op.f('fk_lessons_module_id_curriculum_modules'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons'))
    )
    with op.batch_alter_table('lessons', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_lessons_module_id'), ['module_id'], unique=False)

    op.create_table('match_results',
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('job_id', sa.String(length=32), nullable=False),
    sa.Column('score', sa.Integer(), nullable=False),
    sa.Column('readiness', sa.String(length=12), nullable=False),
    sa.Column('eligibility', sa.String(length=12), nullable=False),
    sa.Column('in_region', sa.Boolean(), nullable=False),
    sa.Column('role_fit', sa.Double(), nullable=False),
    sa.Column('explanation', sa.JSON(), nullable=False),
    sa.Column('computed_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_match_results_job_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_match_results_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'job_id', name=op.f('pk_match_results'))
    )
    with op.batch_alter_table('match_results', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_match_results_readiness'), ['readiness'], unique=False)

    op.create_table('resume_evaluations',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('document_id', sa.String(length=32), nullable=False),
    sa.Column('job_id', sa.String(length=32), nullable=False),
    sa.Column('score', sa.Integer(), nullable=False),
    sa.Column('report', sa.JSON(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['document_id'], ['uploaded_documents.id'], name=op.f('fk_resume_evaluations_document_id_uploaded_documents'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_resume_evaluations_job_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_resume_evaluations_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_resume_evaluations'))
    )
    with op.batch_alter_table('resume_evaluations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_resume_evaluations_user_id'), ['user_id'], unique=False)

    op.create_table('saved_jobs',
    sa.Column('user_id', sa.String(length=32), nullable=False),
    sa.Column('job_id', sa.String(length=32), nullable=False),
    sa.Column('is_target', sa.Boolean(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['job_listings.id'], name=op.f('fk_saved_jobs_job_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_saved_jobs_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'job_id', name=op.f('pk_saved_jobs'))
    )
    op.create_table('application_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('application_id', sa.String(length=32), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_application_events_application_id_applications'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_application_events'))
    )
    with op.batch_alter_table('application_events', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_application_events_application_id'), ['application_id'], unique=False)

    op.create_table('interview_questions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('session_id', sa.String(length=32), nullable=False),
    sa.Column('position', sa.Double(), nullable=False),
    sa.Column('bank_key', sa.String(length=60), nullable=False),
    sa.Column('skill_key', sa.String(length=40), nullable=False),
    sa.Column('prompt', sa.Text(), nullable=False),
    sa.Column('origin', sa.String(length=12), nullable=False),
    sa.Column('is_follow_up', sa.Boolean(), nullable=False),
    sa.Column('rubric', sa.JSON(), nullable=False),
    sa.Column('problem', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['session_id'], ['interview_sessions.id'], name=op.f('fk_interview_questions_session_id_interview_sessions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interview_questions'))
    )
    with op.batch_alter_table('interview_questions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_interview_questions_session_id'), ['session_id'], unique=False)

    op.create_table('interview_responses',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('question_id', sa.Integer(), nullable=False),
    sa.Column('answer', sa.Text(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('test_results', sa.JSON(), nullable=True),
    sa.Column('skipped', sa.Boolean(), nullable=False),
    sa.Column('seconds_spent', sa.Integer(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['question_id'], ['interview_questions.id'], name=op.f('fk_interview_responses_question_id_interview_questions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interview_responses')),
    sa.UniqueConstraint('question_id', name=op.f('uq_interview_responses_question_id'))
    )
    op.create_table('interview_evaluations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response_id', sa.Integer(), nullable=False),
    sa.Column('evaluator', sa.String(length=80), nullable=False),
    sa.Column('score', sa.Integer(), nullable=False),
    sa.Column('dimensions', sa.JSON(), nullable=False),
    sa.Column('feedback', sa.JSON(), nullable=False),
    sa.Column('created_at', app.db.base.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['response_id'], ['interview_responses.id'], name=op.f('fk_interview_evaluations_response_id_interview_responses'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interview_evaluations')),
    sa.UniqueConstraint('response_id', name=op.f('uq_interview_evaluations_response_id'))
    )


def downgrade() -> None:
    op.drop_table('interview_evaluations')
    op.drop_table('interview_responses')
    with op.batch_alter_table('interview_questions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_interview_questions_session_id'))

    op.drop_table('interview_questions')
    with op.batch_alter_table('application_events', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_application_events_application_id'))

    op.drop_table('application_events')
    op.drop_table('saved_jobs')
    with op.batch_alter_table('resume_evaluations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_resume_evaluations_user_id'))

    op.drop_table('resume_evaluations')
    with op.batch_alter_table('match_results', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_match_results_readiness'))

    op.drop_table('match_results')
    with op.batch_alter_table('lessons', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_lessons_module_id'))

    op.drop_table('lessons')
    with op.batch_alter_table('job_skill_requirements', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_job_skill_requirements_skill_key'))
        batch_op.drop_index(batch_op.f('ix_job_skill_requirements_job_id'))

    op.drop_table('job_skill_requirements')
    with op.batch_alter_table('job_places', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_job_places_job_id'))
        batch_op.drop_index(batch_op.f('ix_job_places_country'))
        batch_op.drop_index(batch_op.f('ix_job_places_city'))

    op.drop_table('job_places')
    with op.batch_alter_table('interview_sessions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_interview_sessions_user_id'))
        batch_op.drop_index(batch_op.f('ix_interview_sessions_started_at'))

    op.drop_table('interview_sessions')
    with op.batch_alter_table('applications', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_applications_user_id'))

    op.drop_table('applications')
    with op.batch_alter_table('skill_evidence', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_skill_evidence_candidate_skill_id'))

    op.drop_table('skill_evidence')
    with op.batch_alter_table('job_sync_runs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_job_sync_runs_started_at'))
        batch_op.drop_index(batch_op.f('ix_job_sync_runs_source_id'))

    op.drop_table('job_sync_runs')
    with op.batch_alter_table('job_listings', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_job_listings_verified_at'))
        batch_op.drop_index(batch_op.f('ix_job_listings_source_id'))
        batch_op.drop_index(batch_op.f('ix_job_listings_role_key'))
        batch_op.drop_index('ix_job_listings_open')
        batch_op.drop_index(batch_op.f('ix_job_listings_first_seen_at'))
        batch_op.drop_index(batch_op.f('ix_job_listings_fingerprint'))
        batch_op.drop_index(batch_op.f('ix_job_listings_expired_at'))
        batch_op.drop_index(batch_op.f('ix_job_listings_duplicate_of_id'))
        batch_op.drop_index(batch_op.f('ix_job_listings_company_id'))
        batch_op.drop_index(batch_op.f('ix_job_listings_arrangement'))

    op.drop_table('job_listings')
    with op.batch_alter_table('curriculum_modules', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_curriculum_modules_plan_id'))

    op.drop_table('curriculum_modules')
    with op.batch_alter_table('uploaded_documents', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_uploaded_documents_user_id'))

    op.drop_table('uploaded_documents')
    with op.batch_alter_table('target_roles', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_target_roles_user_id'))

    op.drop_table('target_roles')
    op.drop_table('skill_prerequisites')
    op.drop_table('saved_companies')
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_projects_user_id'))

    op.drop_table('projects')
    with op.batch_alter_table('product_events', schema=None) as batch_op:
        batch_op.drop_index('ix_product_events_user_created')
        batch_op.drop_index('ix_product_events_name_created')

    op.drop_table('product_events')
    with op.batch_alter_table('planner_tasks', schema=None) as batch_op:
        batch_op.drop_index('ix_planner_tasks_user_day')

    op.drop_table('planner_tasks')
    with op.batch_alter_table('notifications', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_notifications_user_id'))

    op.drop_table('notifications')
    with op.batch_alter_table('model_calls', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_model_calls_user_id'))
        batch_op.drop_index(batch_op.f('ix_model_calls_task'))
        batch_op.drop_index(batch_op.f('ix_model_calls_status'))
        batch_op.drop_index('ix_model_calls_created_at')

    op.drop_table('model_calls')
    op.drop_table('lesson_progress')
    with op.batch_alter_table('learning_resources', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_learning_resources_skill_key'))

    op.drop_table('learning_resources')
    op.drop_table('job_sources')
    with op.batch_alter_table('job_alerts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_job_alerts_user_id'))

    op.drop_table('job_alerts')
    with op.batch_alter_table('experiences', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_experiences_user_id'))

    op.drop_table('experiences')
    with op.batch_alter_table('curriculum_plans', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_curriculum_plans_user_id'))

    op.drop_table('curriculum_plans')
    with op.batch_alter_table('company_research', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_company_research_company_id'))

    op.drop_table('company_research')
    with op.batch_alter_table('company_categories', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_company_categories_category'))

    op.drop_table('company_categories')
    with op.batch_alter_table('candidate_skills', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_candidate_skills_user_id'))
        batch_op.drop_index(batch_op.f('ix_candidate_skills_skill_key'))

    op.drop_table('candidate_skills')
    op.drop_table('candidate_profiles')
    op.drop_table('candidate_preferences')
    with op.batch_alter_table('auth_sessions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_auth_sessions_user_id'))
        batch_op.drop_index(batch_op.f('ix_auth_sessions_expires_at'))

    op.drop_table('auth_sessions')
    with op.batch_alter_table('assessment_attempts', schema=None) as batch_op:
        batch_op.drop_index('ix_assessment_attempts_user_skill')

    op.drop_table('assessment_attempts')
    op.drop_table('users')
    op.drop_table('system_state')
    op.drop_table('system_errors')
    with op.batch_alter_table('skills', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_skills_category'))

    op.drop_table('skills')
    op.drop_table('model_cache')
    with op.batch_alter_table('companies', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_companies_name'))

    op.drop_table('companies')
