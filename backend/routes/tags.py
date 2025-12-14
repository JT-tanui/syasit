"""
Tags API Routes
Handles tag management endpoints for the voice assistant.
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
import uuid
import sqlite3

tags_bp = Blueprint('tags', __name__)


def get_db_connection():
    """Get database connection."""
    conn = sqlite3.connect('./conversations.db')
    conn.row_factory = sqlite3.Row
    return conn


@tags_bp.route('/tags', methods=['GET'])
def get_all_tags():
    """Get all available tags."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, color, icon, created_at
            FROM tags
            ORDER BY name ASC
        ''')
        
        tags = []
        for row in cursor.fetchall():
            tags.append({
                'id': row['id'],
                'name': row['name'],
                'color': row['color'],
                'icon': row['icon'],
                'createdAt': row['created_at']
            })
        
        conn.close()
        return jsonify({'tags': tags}), 200
        
    except Exception as e:
        print(f"Error fetching tags: {e}")
        return jsonify({'error': str(e)}), 500


@tags_bp.route('/tags', methods=['POST'])
def create_tag():
    """Create a new tag."""
    try:
        data = request.get_json()
        
        if not data or 'name' not in data:
            return jsonify({'error': 'Tag name is required'}), 400
        
        tag_id = str(uuid.uuid4())
        name = data['name'].strip()
        color = data.get('color', '#3B82F6')
        icon = data.get('icon', '🏷️')
        created_at = int(datetime.now().timestamp())
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO tags (id, name, color, icon, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (tag_id, name, color, icon, created_at))
            
            conn.commit()
            
            tag = {
                'id': tag_id,
                'name': name,
                'color': color,
                'icon': icon,
                'createdAt': created_at
            }
            
            conn.close()
            return jsonify({'tag': tag}), 201
            
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({'error': 'Tag with this name already exists'}), 409
        
    except Exception as e:
        print(f"Error creating tag: {e}")
        return jsonify({'error': str(e)}), 500


@tags_bp.route('/tags/<tag_id>', methods=['DELETE'])
def delete_tag(tag_id):
    """Delete a tag."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if tag exists
        cursor.execute('SELECT id FROM tags WHERE id = ?', (tag_id,))
        if not cursor.fetchone():
            conn.close()
            return jsonify({'error': 'Tag not found'}), 404
        
        # Delete tag (will cascade delete from conversation_tags)
        cursor.execute('DELETE FROM tags WHERE id = ?', (tag_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True}), 200
        
    except Exception as e:
        print(f"Error deleting tag: {e}")
        return jsonify({'error': str(e)}), 500


@tags_bp.route('/tags/<tag_id>', methods=['PATCH'])
def update_tag(tag_id):
    """Update a tag."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if tag exists
        cursor.execute('SELECT * FROM tags WHERE id = ?', (tag_id,))
        tag = cursor.fetchone()
        if not tag:
            conn.close()
            return jsonify({'error': 'Tag not found'}), 404
        
        # Build update query
        updates = []
        params = []
        
        if 'name' in data:
            updates.append('name = ?')
            params.append(data['name'].strip())
        
        if 'color' in data:
            updates.append('color = ?')
            params.append(data['color'])
        
        if 'icon' in data:
            updates.append('icon = ?')
            params.append(data['icon'])
        
        if not updates:
            conn.close()
            return jsonify({'error': 'No valid fields to update'}), 400
        
        params.append(tag_id)
        query = f"UPDATE tags SET {', '.join(updates)} WHERE id = ?"
        
        try:
            cursor.execute(query, params)
            conn.commit()
            
            # Fetch updated tag
            cursor.execute('SELECT * FROM tags WHERE id = ?', (tag_id,))
            updated_tag = cursor.fetchone()
            
            result = {
                'id': updated_tag['id'],
                'name': updated_tag['name'],
                'color': updated_tag['color'],
                'icon': updated_tag['icon'],
                'createdAt': updated_tag['created_at']
            }
            
            conn.close()
            return jsonify({'tag': result}), 200
            
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({'error': 'Tag with this name already exists'}), 409
        
    except Exception as e:
        print(f"Error updating tag: {e}")
        return jsonify({'error': str(e)}), 500
