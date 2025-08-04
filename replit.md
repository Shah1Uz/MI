# Telegram Circle Video Bot

## Overview

This is a Telegram bot that converts regular videos and images into circular videos (kruzhok format) for Telegram messaging. The bot is designed for Uzbek-speaking users and provides a simple interface to transform media files into the circular video format commonly used in Telegram. Users can upload videos or images, and the bot processes them to create circular videos that can be shared as Telegram's native circle video format.

## Recent Changes

**STRICT Subscription Limits and Payment System Implementation (August 2025)**
- ✅ FIXED: Enforced STRICT 5 kruzhok limit (reduced from 10)
- ✅ FIXED: Handler conflicts causing `/payments` command to fail
- ✅ FIXED: User limit bypass vulnerability - now properly blocks creation
- Added premium package system (100 kruzhoks for 20,000 som)
- Payment verification through admin with screenshot uploads
- Automatic limit tracking and referral bonus calculation
- Admin payment approval/rejection system with notifications
- Card number: 9860290101626056 for payments
- Complete user journey from limit reached to premium purchase
- Enhanced database with PaymentRequest table and user limit columns
- User limit strictly enforced: No kruzhok creation beyond 5 without payment

**Referral System and Admin Panel Implementation (August 2025)**
- Added comprehensive referral system with unique codes and tracking
- Implemented multi-language admin panel with statistics
- Added broadcast messaging system for administrators
- Enhanced user management with referral statistics
- Added commands: /referral, /admin, /broadcast, /top_referrers, /stats, /payments
- Integrated referral link processing in /start command
- Database expanded with Users, BroadcastMessage, PaymentRequest tables
- All features working in Uzbek, Russian, and English languages

**Migration to Replit Environment (August 2025)**
- Successfully migrated from Replit Agent to standard Replit environment
- Fixed security vulnerability by removing hardcoded BOT_TOKEN from source code
- Configured PostgreSQL database with proper environment variables
- Installed all required dependencies (FFmpeg, Python packages)
- Verified bot connectivity and database functionality
- Bot is now running and ready for production use

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Bot Framework
- **Technology**: Python with pyTeleBot library
- **Design Pattern**: Event-driven webhook/polling architecture
- **Rationale**: PyTeleBot provides a simple and reliable way to interact with Telegram's Bot API, handling message routing and file operations efficiently

### Media Processing Pipeline
- **Input Handling**: Accepts both video and image files from users
- **Processing Approach**: Likely uses FFmpeg or similar media processing tools via subprocess calls
- **Output Format**: Generates circular video format compatible with Telegram's kruzhok feature
- **Temporary File Management**: Uses Python's tempfile module for secure temporary file handling during processing

### User Interface Design
- **Multi-Language Support**: Complete 3-language interface (Uzbek, Russian, English) with database-stored user preferences
- **Language Selection**: Interactive language picker on /start command with flag emojis
- **Interaction Flow**: Three-step process (upload → select effect → receive result)
- **Effect Selection**: 5 different video effects with professional inline keyboard buttons (📹 Oddiy, 🔍 Zoom, 🌫️ Blur, 🌈 Rang, 🔄 Aylanish)
- **Command Structure**: Enhanced commands (/start, /history, /hide, /lang) for user control, all localized
- **User State Management**: Tracks user's current state (choosing_effect) and stored media files
- **User Feedback**: Real-time status updates during processing with emoji-enhanced messages
- **Media History**: PostgreSQL database integration for storing and retrieving user's kruzhok history
- **Dynamic Language Switching**: Users can change language anytime via /lang command

### Error Handling
- **File Validation**: Checks for supported media formats before processing
- **User Feedback**: Clear error messages in Uzbek for unsupported formats or processing failures
- **Logging**: Comprehensive logging system for debugging and monitoring

### Configuration Management
- **Environment Variables**: Bot token stored as environment variable for security
- **Message Localization**: Centralized message dictionary for easy translation management

## External Dependencies

### Telegram Bot API
- **Purpose**: Core messaging and file handling functionality
- **Library**: pyTeleBot (telebot)
- **Integration**: Handles message reception, file downloads, and response delivery

### Database System
- **Technology**: PostgreSQL with SQLAlchemy ORM
- **Purpose**: Stores user kruzhok history, effects, and metadata
- **Tables**: user_history (tracks all created kruzhoks with timestamps and effects)
- **Integration**: Automatic saving of successful kruzhok creations

### Media Processing Tools
- **Tool**: FFmpeg (executed via subprocess)
- **Purpose**: Video and image manipulation for circular format conversion
- **Integration**: Command-line execution for media transformation

### System Dependencies
- **Python Standard Library**: tempfile, subprocess, pathlib, logging, os, time
- **Database Libraries**: psycopg2-binary, sqlalchemy
- **File System**: Temporary directory usage for media processing workflow

### Runtime Environment
- **Platform**: Cross-platform Python application
- **Deployment**: Designed for containerized or server deployment with environment variable configuration
- **Database**: PostgreSQL database with automatic table creation