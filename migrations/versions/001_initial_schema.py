"""Initial schema creation with all core models

Revision ID: 001_initial_schema
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial database schema"""
    
    # Create user table
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), nullable=False, primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, default="patient"),
        sa.Column("phone", sa.String(20), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_role", "users", ["role"])

    # Create appointment table
    op.create_table(
        "appointments",
        sa.Column("id", sa.String(36), nullable=False, primary_key=True),
        sa.Column("patient_id", sa.String(36), nullable=False),
        sa.Column("provider_id", sa.String(36), nullable=False),
        sa.Column("scheduled_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("service_type", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, default="SCHEDULED"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["patient_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["provider_id"], ["users.id"]),
    )
    op.create_index("ix_appointments_patient_id", "appointments", ["patient_id"])
    op.create_index("ix_appointments_provider_id", "appointments", ["provider_id"])
    op.create_index("ix_appointments_scheduled_time", "appointments", ["scheduled_time"])
    op.create_index("ix_appointments_status", "appointments", ["status"])

    # Create chat_conversation table
    op.create_table(
        "chat_conversations",
        sa.Column("id", sa.String(36), nullable=False, primary_key=True),
        sa.Column("appointment_id", sa.String(36), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["appointment_id"], ["appointments.id"]),
    )
    op.create_index("ix_chat_conversations_appointment_id", "chat_conversations", ["appointment_id"])

    # Create conversation participants (many-to-many table)
    op.create_table(
        "conversation_participants",
        sa.Column("conversation_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["chat_conversations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("conversation_id", "user_id"),
    )
    op.create_index("ix_conversation_participants_user_id", "conversation_participants", ["user_id"])

    # Create chat_message table
    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(36), nullable=False, primary_key=True),
        sa.Column("conversation_id", sa.String(36), nullable=False),
        sa.Column("sender_id", sa.String(36), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("read_status", sa.Boolean(), nullable=False, default=False),
        sa.Column("reactions", sa.JSON(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["chat_conversations.id"]),
        sa.ForeignKeyConstraint(["sender_id"], ["users.id"]),
    )
    op.create_index("ix_chat_messages_conversation_id", "chat_messages", ["conversation_id"])
    op.create_index("ix_chat_messages_sender_id", "chat_messages", ["sender_id"])
    op.create_index("ix_chat_messages_created_at", "chat_messages", ["created_at"])
    op.create_index("ix_chat_messages_conversation_created", "chat_messages", 
                    ["conversation_id", "created_at"])

    # Create user_presence table
    op.create_table(
        "user_presence",
        sa.Column("id", sa.String(36), nullable=False, primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False, default="OFFLINE"),
        sa.Column("device_info", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
    )
    op.create_index("ix_user_presence_user_id", "user_presence", ["user_id"])
    op.create_index("ix_user_presence_status", "user_presence", ["status"])


def downgrade() -> None:
    """Drop all tables"""
    op.drop_index("ix_user_presence_status")
    op.drop_index("ix_user_presence_user_id")
    op.drop_table("user_presence")

    op.drop_index("ix_chat_messages_conversation_created")
    op.drop_index("ix_chat_messages_created_at")
    op.drop_index("ix_chat_messages_sender_id")
    op.drop_index("ix_chat_messages_conversation_id")
    op.drop_table("chat_messages")

    op.drop_index("ix_conversation_participants_user_id")
    op.drop_table("conversation_participants")

    op.drop_index("ix_chat_conversations_appointment_id")
    op.drop_table("chat_conversations")

    op.drop_index("ix_appointments_status")
    op.drop_index("ix_appointments_scheduled_time")
    op.drop_index("ix_appointments_provider_id")
    op.drop_index("ix_appointments_patient_id")
    op.drop_table("appointments")

    op.drop_index("ix_users_role")
    op.drop_index("ix_users_email")
    op.drop_table("users")
