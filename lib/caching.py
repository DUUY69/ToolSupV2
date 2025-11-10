"""
Caching functionality for ToolSub_V2
Adapted from ScholarLens improvements/caching.py
"""
import os
import pickle
import logging
import time
import hashlib
import json
from typing import Any, Optional
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PersistentCacheHandler:
    """Handles safe serialization for caching complex objects"""
    
    @staticmethod
    def safe_copy(obj):
        """Creates a safe copy for serialization by removing unpicklable objects"""
        if isinstance(obj, (str, int, float, bool, type(None))):
            return obj
        
        if isinstance(obj, (list, tuple)):
            return [PersistentCacheHandler.safe_copy(x) for x in obj]
        
        if isinstance(obj, dict):
            return {k: PersistentCacheHandler.safe_copy(v) for k, v in obj.items()}
        
        # Catch unpicklable objects like locks, threads, etc.
        try:
            pickle.dumps(obj)
            return obj
        except (TypeError, pickle.PickleError):
            return f"<Unpicklable:{obj.__class__.__name__}>"

    @staticmethod
    def serialize(obj):
        """Safely serialize an object for caching"""
        try:
            safe_obj = PersistentCacheHandler.safe_copy(obj)
            return pickle.dumps(safe_obj)
        except Exception as e:
            logger.error(f"Serialization error: {str(e)}")
            return pickle.dumps({
                "_cache_error": True,
                "error_type": str(type(e).__name__),
                "error_msg": str(e)
            })
    
    @staticmethod
    def deserialize(data):
        """Deserialize cached data"""
        try:
            obj = pickle.loads(data)
            if isinstance(obj, dict) and obj.get("_cache_error", False):
                logger.warning(f"Retrieved cache had error: {obj.get('error_msg')}")
                return None
            return obj
        except Exception as e:
            logger.error(f"Deserialization error: {str(e)}")
            return None

class FileCache:
    """File-based cache with TTL support"""
    
    def __init__(self, cache_dir: str = '.cache/toolsub_v2'):
        """Initialize the file cache"""
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Using file cache at {cache_dir}")
    
    def _get_cache_path(self, key: str) -> Path:
        """Get the file path for a cache key"""
        hashed_key = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{hashed_key}.pickle"
    
    def get(self, key: str) -> Optional[Any]:
        """Get a value from the cache"""
        path = self._get_cache_path(key)
        
        if not path.exists():
            return None
        
        try:
            # Check if expired
            metadata_path = path.with_suffix('.pickle.meta')
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                    if 'expiration' in metadata and metadata['expiration'] < time.time():
                        self.delete(key)
                        return None
            
            # Read cached value
            with open(path, 'rb') as f:
                data = f.read()
                return PersistentCacheHandler.deserialize(data)
        except Exception as e:
            logger.error(f"Error getting value from cache: {e}")
            return None
    
    def set(self, key: str, value: Any, expiration: Optional[int] = None) -> None:
        """Set a value in the cache with optional expiration in seconds"""
        path = self._get_cache_path(key)
        
        try:
            # Save cache value
            with open(path, 'wb') as f:
                serialized = PersistentCacheHandler.serialize(value)
                f.write(serialized)
            
            # Save metadata if expiration is set
            if expiration:
                metadata_path = path.with_suffix('.pickle.meta')
                with open(metadata_path, 'w') as f:
                    metadata = {
                        'key': key,
                        'created': time.time(),
                        'expiration': time.time() + expiration
                    }
                    json.dump(metadata, f)
        except Exception as e:
            logger.error(f"Error setting value in cache: {e}")
    
    def delete(self, key: str) -> None:
        """Delete a value from the cache"""
        path = self._get_cache_path(key)
        metadata_path = path.with_suffix('.pickle.meta')
        
        try:
            if path.exists():
                path.unlink()
            if metadata_path.exists():
                metadata_path.unlink()
        except Exception as e:
            logger.error(f"Error deleting from cache: {e}")
    
    def has(self, key: str) -> bool:
        """Check if a key exists in the cache"""
        path = self._get_cache_path(key)
        
        if not path.exists():
            return False
        
        # Check expiration
        metadata_path = path.with_suffix('.pickle.meta')
        if metadata_path.exists():
            try:
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                    if 'expiration' in metadata and metadata['expiration'] < time.time():
                        return False
            except:
                return False
        
        return True

class SimpleCacheManager:
    """Simple cache manager using file cache"""
    
    def __init__(self, cache_dir: str = '.cache/toolsub_v2'):
        """Initialize the cache manager"""
        self.cache = FileCache(cache_dir=cache_dir)
        logger.info(f"Cache manager initialized at {cache_dir}")
    
    def get(self, key: str) -> Optional[Any]:
        """Get a value from the cache"""
        return self.cache.get(key)
    
    def set(self, key: str, value: Any, expiration: Optional[int] = None) -> None:
        """Set a value in the cache"""
        self.cache.set(key, value, expiration)
    
    def delete(self, key: str) -> None:
        """Delete a value from the cache"""
        self.cache.delete(key)
    
    def has(self, key: str) -> bool:
        """Check if a key exists in the cache"""
        return self.cache.has(key)
    
    def clear_all(self, key_prefix: str = '') -> None:
        """Clear all cache entries or those with a specific prefix"""
        try:
            count = 0
            for file_path in self.cache.cache_dir.glob('*.pickle'):
                if not key_prefix or file_path.stem.startswith(key_prefix):
                    file_path.unlink()
                    # Remove metadata file
                    meta_path = file_path.with_suffix('.pickle.meta')
                    if meta_path.exists():
                        meta_path.unlink()
                    count += 1
            logger.info(f"Cleared {count} cache entries")
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")

# Global cache manager instance
cache_manager = SimpleCacheManager()

def get_cache_manager():
    """Get the singleton cache manager instance"""
    return cache_manager

