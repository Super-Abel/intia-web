from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime, date
from enum import Enum


# Enums pour les types et statuts
class InsuranceType(str, Enum):
    """Types d'assurance disponibles"""
    AUTO = "auto"
    HOME = "home"
    HEALTH = "health"
    LIFE = "life"
    TRAVEL = "travel"


class InsuranceStatus(str, Enum):
    """Statuts d'assurance possibles"""
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    SUSPENDED = "suspended"


class UserRole(str, Enum):
    """Rôles utilisateur"""
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"


# Schémas de base (shared properties)
class BranchBase(BaseModel):
    """Propriétés de base d'une branche"""
    name: str = Field(..., min_length=2, max_length=100)
    code: str = Field(..., min_length=2, max_length=10)


class ClientBase(BaseModel):
    """Propriétés de base d'un client"""
    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    branch_id: int


class InsuranceBase(BaseModel):
    """Propriétés de base d'une assurance"""
    policy_number: str = Field(..., min_length=5, max_length=50)
    type: InsuranceType
    amount: float = Field(..., gt=0)
    start_date: date
    end_date: date
    status: InsuranceStatus = InsuranceStatus.ACTIVE
    client_id: int
    branch_id: int

    @validator('end_date')
    def end_date_must_be_after_start_date(cls, v, values):
        """Valide que la date de fin est après la date de début"""
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('La date de fin doit être postérieure à la date de début')
        return v


class UserBase(BaseModel):
    """Propriétés de base d'un utilisateur"""
    username: str = Field(..., min_length=3, max_length=80)
    email: EmailStr
    role: UserRole = UserRole.USER
    branch_id: int


# Schémas de création (Create)
class BranchCreate(BranchBase):
    """Schéma pour créer une branche"""
    pass


class ClientCreate(ClientBase):
    """Schéma pour créer un client"""
    pass


class InsuranceCreate(InsuranceBase):
    """Schéma pour créer une assurance"""
    pass


class UserCreate(UserBase):
    """Schéma pour créer un utilisateur"""
    password: str = Field(..., min_length=8)


# Schémas de mise à jour (Update)
class ClientUpdate(BaseModel):
    """Schéma pour mettre à jour un client (tous les champs optionnels)"""
    first_name: Optional[str] = Field(None, min_length=2, max_length=100)
    last_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    branch_id: Optional[int] = None


class InsuranceUpdate(BaseModel):
    """Schéma pour mettre à jour une assurance"""
    policy_number: Optional[str] = Field(None, min_length=5, max_length=50)
    type: Optional[InsuranceType] = None
    amount: Optional[float] = Field(None, gt=0)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[InsuranceStatus] = None
    client_id: Optional[int] = None
    branch_id: Optional[int] = None


# Schémas de réponse (Response)
class Branch(BranchBase):
    """Schéma de réponse pour une branche"""
    id: int
    created_at: datetime

    class Config:
        from_attributes = True  # Permet la conversion depuis ORM


class Client(ClientBase):
    """Schéma de réponse pour un client"""
    id: int
    created_at: datetime
    updated_at: datetime
    branch: Optional[Branch] = None

    class Config:
        from_attributes = True


class Insurance(InsuranceBase):
    """Schéma de réponse pour une assurance"""
    id: int
    created_at: datetime
    updated_at: datetime
    branch: Optional[Branch] = None
    client: Optional[Client] = None

    class Config:
        from_attributes = True


class User(UserBase):
    """Schéma de réponse pour un utilisateur"""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    branch: Optional[Branch] = None

    class Config:
        from_attributes = True


# Schémas d'authentification
class Token(BaseModel):
    """Schéma pour le token JWT"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: User


class TokenData(BaseModel):
    """Données contenues dans le token"""
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None


class LoginRequest(BaseModel):
    """Schéma pour la requête de login"""
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    """Schéma pour changer le mot de passe"""
    old_password: str
    new_password: str = Field(..., min_length=8)


# Schémas de pagination
class PaginationMeta(BaseModel):
    """Métadonnées de pagination"""
    page: int
    per_page: int
    total: int
    pages: int
    has_prev: bool
    has_next: bool


class ClientPaginatedResponse(BaseModel):
    """Réponse paginée pour les clients"""
    items: List[Client]
    pagination: PaginationMeta


class InsurancePaginatedResponse(BaseModel):
    """Réponse paginée pour les assurances"""
    items: List[Insurance]
    pagination: PaginationMeta


# Schéma de réponse standard
class MessageResponse(BaseModel):
    """Réponse standard avec message"""
    message: str
    detail: Optional[str] = None


class ErrorResponse(BaseModel):
    """Réponse d'erreur standard"""
    error: bool = True
    message: str
    detail: Optional[str] = None
    code: Optional[str] = None


# Schémas pour l'audit
class AuditLog(BaseModel):
    """Schéma de réponse pour un log d'audit"""
    id: int
    user_id: Optional[int]
    username: Optional[str]
    action: str
    entity_type: str
    entity_id: Optional[int]
    details: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# Schéma de santé de l'API
class HealthCheck(BaseModel):
    """Schéma pour le health check"""
    status: str
    database: str
    version: str
