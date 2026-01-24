from .base import *
import os

DEBUG = True
ALLOWED_HOSTS = ['*']

# For development, allow any host
if os.getenv('ALLOWED_HOSTS'):
    ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')