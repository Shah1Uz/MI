"""Database models for Kruzhok Bot"""

import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, BigInteger, String, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class UserHistory(Base):
    """Model to store user's kruzhok video history"""
    __tablename__ = 'user_history'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    file_id = Column(String(200), nullable=False)  # Telegram file_id for kruzhok
    original_media_type = Column(String(20), nullable=False)  # 'video' or 'photo'
    effect_type = Column(Integer, nullable=False)  # 1-5 effect types
    effect_name = Column(String(50), nullable=False)  # Effect name in Uzbek
    created_at = Column(DateTime, default=datetime.utcnow)
    file_size = Column(Integer, nullable=True)  # File size in bytes
    
    def __repr__(self):
        return f"<UserHistory(user_id={self.user_id}, effect={self.effect_name}, created_at={self.created_at})>"

class UserLanguage(Base):
    """Model to store user's preferred language"""
    __tablename__ = 'user_language'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False, unique=True, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    language_code = Column(String(10), nullable=False, default='uz')  # uz, ru, en
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<UserLanguage(user_id={self.user_id}, language={self.language_code})>"

class User(Base):
    """Model to store users and referral information"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False, unique=True, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    referred_by = Column(BigInteger, nullable=True, index=True)  # User ID who referred this user
    referral_code = Column(String(20), nullable=True, unique=True, index=True)
    total_referrals = Column(Integer, default=0)  # Cache for total referrals count
    is_admin = Column(Boolean, default=False)
    is_blocked = Column(Boolean, default=False)
    kruzhoks_created = Column(Integer, default=0)  # How many kruzhoks user has created
    kruzhoks_limit = Column(Integer, default=10)  # Free limit is 10
    premium_kruzhoks = Column(Integer, default=0)  # Premium kruzhoks purchased
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<User(user_id={self.user_id}, username={self.username}, referrals={self.total_referrals})>"

class BroadcastMessage(Base):
    """Model to store broadcast messages sent by admin"""
    __tablename__ = 'broadcast_messages'
    
    id = Column(Integer, primary_key=True)
    admin_user_id = Column(BigInteger, nullable=False)
    message_text = Column(Text, nullable=False)
    message_type = Column(String(20), default='text')  # text, photo, video, etc.
    sent_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    total_users = Column(Integer, default=0)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<BroadcastMessage(id={self.id}, sent={self.sent_count}/{self.total_users})>"

class PaymentRequest(Base):
    """Model to store payment verification requests"""
    __tablename__ = 'payment_requests'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    amount = Column(Integer, nullable=False)  # Amount in som
    kruzhoks_count = Column(Integer, nullable=False)  # How many kruzhoks to add
    payment_screenshot = Column(String(200), nullable=True)  # Telegram file_id of screenshot
    status = Column(String(20), default='pending')  # pending, approved, rejected
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    processed_by = Column(BigInteger, nullable=True)  # Admin who processed the request
    
    def __repr__(self):
        return f"<PaymentRequest(user_id={self.user_id}, amount={self.amount}, status={self.status})>"

# Database setup
DATABASE_URL = os.environ.get('DATABASE_URL')
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required")

engine = create_engine(
    DATABASE_URL, 
    echo=False,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args={"sslmode": "require"}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_tables():
    """Create all tables"""
    Base.metadata.create_all(bind=engine)

def get_db_session():
    """Get database session"""
    return SessionLocal()

def save_user_history(user_id, username, first_name, file_id, original_media_type, effect_type, effect_name, file_size=None):
    """Save user's kruzhok to history"""
    session = get_db_session()
    try:
        history_entry = UserHistory(
            user_id=user_id,
            username=username,
            first_name=first_name,
            file_id=file_id,
            original_media_type=original_media_type,
            effect_type=effect_type,
            effect_name=effect_name,
            file_size=file_size
        )
        session.add(history_entry)
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Error saving history: {e}")
        return False
    finally:
        session.close()

def get_user_history(user_id, limit=10):
    """Get user's recent kruzhok history"""
    session = get_db_session()
    try:
        history = session.query(UserHistory).filter(
            UserHistory.user_id == user_id
        ).order_by(
            UserHistory.created_at.desc()
        ).limit(limit).all()
        return history
    except Exception as e:
        print(f"Error getting history: {e}")
        return []
    finally:
        session.close()

def get_total_user_kruzhoks(user_id):
    """Get total count of user's kruzhoks"""
    session = get_db_session()
    try:
        count = session.query(UserHistory).filter(
            UserHistory.user_id == user_id
        ).count()
        return count
    except Exception as e:
        print(f"Error getting count: {e}")
        return 0
    finally:
        session.close()

def set_user_language(user_id, username, first_name, language_code):
    """Set or update user's preferred language"""
    session = get_db_session()
    try:
        # Check if user language record exists
        user_lang = session.query(UserLanguage).filter(
            UserLanguage.user_id == user_id
        ).first()
        
        if user_lang:
            # Update existing record
            user_lang.language_code = language_code
            user_lang.username = username
            user_lang.first_name = first_name
            user_lang.updated_at = datetime.utcnow()
        else:
            # Create new record
            user_lang = UserLanguage(
                user_id=user_id,
                username=username,
                first_name=first_name,
                language_code=language_code
            )
            session.add(user_lang)
        
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Error setting user language: {e}")
        return False
    finally:
        session.close()

def get_user_language(user_id):
    """Get user's preferred language, default to 'uz' if not set"""
    session = get_db_session()
    try:
        user_lang = session.query(UserLanguage).filter(
            UserLanguage.user_id == user_id
        ).first()
        
        if user_lang:
            return user_lang.language_code
        else:
            return 'uz'  # Default to Uzbek
    except Exception as e:
        print(f"Error getting user language: {e}")
        return 'uz'
    finally:
        session.close()

# Referral and User Management Functions

def create_or_update_user(user_id, username, first_name, last_name=None, referred_by=None):
    """Create or update user record"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        
        if user:
            # Update existing user
            user.username = username
            user.first_name = first_name
            user.last_name = last_name
            user.last_active = datetime.utcnow()
        else:
            # Create new user
            import random
            import string
            referral_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            
            user = User(
                user_id=user_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                referred_by=referred_by,
                referral_code=referral_code
            )
            session.add(user)
            
            # If this user was referred, update referrer's count
            if referred_by:
                referrer = session.query(User).filter(User.user_id == referred_by).first()
                if referrer:
                    referrer.total_referrals += 1
        
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Error creating/updating user: {e}")
        return False
    finally:
        session.close()

def get_user_by_referral_code(referral_code):
    """Get user by referral code"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.referral_code == referral_code).first()
        return user.user_id if user else None
    except Exception as e:
        print(f"Error getting user by referral code: {e}")
        return None
    finally:
        session.close()

def get_user_referral_stats(user_id):
    """Get user's referral statistics"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if user:
            # Get list of referred users
            referred_users = session.query(User).filter(User.referred_by == user_id).all()
            return {
                'referral_code': user.referral_code,
                'total_referrals': user.total_referrals,
                'referred_users': [(u.first_name, u.username, u.created_at) for u in referred_users]
            }
        return None
    except Exception as e:
        print(f"Error getting referral stats: {e}")
        return None
    finally:
        session.close()

def get_admin_stats():
    """Get admin statistics"""
    session = get_db_session()
    try:
        total_users = session.query(User).count()
        total_kruzhoks = session.query(UserHistory).count()
        total_referrals = session.query(User).filter(User.referred_by.isnot(None)).count()
        
        # Top referrers
        top_referrers = session.query(User).filter(User.total_referrals > 0).order_by(User.total_referrals.desc()).limit(10).all()
        
        return {
            'total_users': total_users,
            'total_kruzhoks': total_kruzhoks,
            'total_referrals': total_referrals,
            'top_referrers': [(u.first_name, u.username, u.total_referrals) for u in top_referrers]
        }
    except Exception as e:
        print(f"Error getting admin stats: {e}")
        return None
    finally:
        session.close()

def get_all_active_users():
    """Get all active users for broadcasting"""
    session = get_db_session()
    try:
        users = session.query(User).filter(User.is_blocked == False).all()
        return [u.user_id for u in users]
    except Exception as e:
        print(f"Error getting active users: {e}")
        return []
    finally:
        session.close()

def set_user_admin(user_id, is_admin=True):
    """Set user as admin"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if user:
            user.is_admin = is_admin
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        print(f"Error setting admin: {e}")
        return False
    finally:
        session.close()

def is_user_admin(user_id):
    """Check if user is admin"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        return user.is_admin if user else False
    except Exception as e:
        print(f"Error checking admin: {e}")
        return False
    finally:
        session.close()

def save_broadcast_message(admin_user_id, message_text, message_type='text', total_users=0):
    """Save broadcast message"""
    session = get_db_session()
    try:
        broadcast = BroadcastMessage(
            admin_user_id=admin_user_id,
            message_text=message_text,
            message_type=message_type,
            total_users=total_users
        )
        session.add(broadcast)
        session.commit()
        return broadcast.id
    except Exception as e:
        session.rollback()
        print(f"Error saving broadcast: {e}")
        return None
    finally:
        session.close()

def update_broadcast_stats(broadcast_id, sent_count, failed_count, is_completed=False):
    """Update broadcast statistics"""
    session = get_db_session()
    try:
        broadcast = session.query(BroadcastMessage).filter(BroadcastMessage.id == broadcast_id).first()
        if broadcast:
            broadcast.sent_count = sent_count
            broadcast.failed_count = failed_count
            broadcast.is_completed = is_completed
            if is_completed:
                broadcast.completed_at = datetime.utcnow()
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        print(f"Error updating broadcast stats: {e}")
        return False
    finally:
        session.close()

def get_user_kruzhok_stats(user_id):
    """Get user's kruzhok creation statistics"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return {'created': 0, 'limit': 5, 'premium': 0, 'can_create': True}
        
        # Calculate total limit (free + referral bonus + premium)
        referral_bonus = (user.total_referrals // 5) * 10  # 10 kruzhoks per 5 referrals
        total_limit = user.kruzhoks_limit + referral_bonus + user.premium_kruzhoks
        
        return {
            'created': user.kruzhoks_created,
            'limit': user.kruzhoks_limit,
            'referral_bonus': referral_bonus,
            'premium': user.premium_kruzhoks,
            'total_limit': total_limit,
            'can_create': user.kruzhoks_created < total_limit or user.is_admin
        }
    except Exception as e:
        print(f"Error getting kruzhok stats: {e}")
        return {'created': 0, 'limit': 5, 'premium': 0, 'can_create': True}
    finally:
        session.close()

def increment_user_kruzhoks(user_id):
    """Increment user's kruzhok count after successful creation"""
    session = get_db_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if user:
            user.kruzhoks_created += 1
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        print(f"Error incrementing kruzhoks: {e}")
        return False
    finally:
        session.close()

def create_payment_request(user_id, username, first_name, amount, kruzhoks_count):
    """Create a new payment request"""
    session = get_db_session()
    try:
        payment_request = PaymentRequest(
            user_id=user_id,
            username=username,
            first_name=first_name,
            amount=amount,
            kruzhoks_count=kruzhoks_count,
            status='pending'
        )
        session.add(payment_request)
        session.commit()
        return payment_request.id
    except Exception as e:
        session.rollback()
        print(f"Error creating payment request: {e}")
        return None
    finally:
        session.close()

def update_payment_screenshot(payment_id, screenshot_file_id):
    """Update payment request with screenshot"""
    session = get_db_session()
    try:
        payment = session.query(PaymentRequest).filter(PaymentRequest.id == payment_id).first()
        if payment:
            payment.payment_screenshot = screenshot_file_id
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        print(f"Error updating payment screenshot: {e}")
        return False
    finally:
        session.close()

def get_pending_payments():
    """Get all pending payment requests for admin"""
    session = get_db_session()
    try:
        payments = session.query(PaymentRequest).filter(
            PaymentRequest.status == 'pending'
        ).order_by(PaymentRequest.created_at.desc()).all()
        return payments
    except Exception as e:
        print(f"Error getting pending payments: {e}")
        return []
    finally:
        session.close()

def approve_payment(payment_id, admin_user_id):
    """Approve payment and add kruzhoks to user"""
    session = get_db_session()
    try:
        payment = session.query(PaymentRequest).filter(PaymentRequest.id == payment_id).first()
        if not payment:
            return False
        
        # Update payment status
        payment.status = 'approved'
        payment.processed_at = datetime.utcnow()
        payment.processed_by = admin_user_id
        
        # Add kruzhoks to user
        user = session.query(User).filter(User.user_id == payment.user_id).first()
        if user:
            user.premium_kruzhoks += payment.kruzhoks_count
        
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Error approving payment: {e}")
        return False
    finally:
        session.close()

def reject_payment(payment_id, admin_user_id, reason=None):
    """Reject payment request"""
    session = get_db_session()
    try:
        payment = session.query(PaymentRequest).filter(PaymentRequest.id == payment_id).first()
        if not payment:
            return False
        
        payment.status = 'rejected'
        payment.processed_at = datetime.utcnow()
        payment.processed_by = admin_user_id
        if reason:
            payment.admin_notes = reason
        
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Error rejecting payment: {e}")
        return False
    finally:
        session.close()