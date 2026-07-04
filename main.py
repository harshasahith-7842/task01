import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Create our FastAPI application instance
app = FastAPI(title="Simple Notes App Backend")

# Database name
DB_FILE = "notes.db"

# -------------------------------------------------------------
# DATABASE SETUP
# -------------------------------------------------------------
def init_db():
    """
    Initializes the SQLite database. 
    It creates a 'notes' table if it doesn't already exist.
    """
    connection = sqlite3.connect(DB_FILE)
    cursor = connection.cursor()
    # Create the table with columns: id (autoincrement), title, content, color, and created_at
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            color TEXT DEFAULT '#fef08a',
            created_at TEXT NOT NULL
        )
    """)
    connection.commit()
    connection.close()

# Run database initialization when the script starts
init_db()


# -------------------------------------------------------------
# DATA MODELS (Pydantic)
# -------------------------------------------------------------
class NoteCreate(BaseModel):
    """
    This defines what data we expect from the frontend when creating a note.
    """
    title: str
    content: str
    color: str = "#fef08a"  # Default light yellow pastel color


# -------------------------------------------------------------
# API ENDPOINTS
# -------------------------------------------------------------

@app.get("/api/notes")
def get_notes():
    """
    Fetch all notes from the database, sorted by creation time (newest first).
    """
    try:
        connection = sqlite3.connect(DB_FILE)
        # Configure row_factory to return dict-like structures instead of tuples
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        
        cursor.execute("SELECT * FROM notes ORDER BY datetime(created_at) DESC")
        rows = cursor.fetchall()
        
        # Convert SQLite rows into a list of Python dictionaries
        notes = []
        for row in rows:
            notes.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "color": row["color"],
                "created_at": row["created_at"]
            })
        
        return notes
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        connection.close()


@app.post("/api/notes", status_code=201)
def create_note(note: NoteCreate):
    """
    Create and save a new note to the database.
    """
    # Validation: Ensure title or content is not empty
    if not note.title.strip() and not note.content.strip():
        raise HTTPException(status_code=400, detail="Note must have either a title or content")
    
    current_time = datetime.now().isoformat()
    
    try:
        connection = sqlite3.connect(DB_FILE)
        cursor = connection.cursor()
        
        cursor.execute(
            "INSERT INTO notes (title, content, color, created_at) VALUES (?, ?, ?, ?)",
            (note.title.strip(), note.content.strip(), note.color, current_time)
        )
        connection.commit()
        
        # Get the ID of the note we just inserted
        new_id = cursor.lastrowid
        
        return {
            "id": new_id,
            "title": note.title.strip(),
            "content": note.content.strip(),
            "color": note.color,
            "created_at": current_time
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        connection.close()


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int):
    """
    Delete a note from the database by its ID.
    """
    try:
        connection = sqlite3.connect(DB_FILE)
        cursor = connection.cursor()
        
        # Check if the note exists first
        cursor.execute("SELECT id FROM notes WHERE id = ?", (note_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Note not found")
        
        # Delete the note
        cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        connection.commit()
        
        return {"message": f"Note with ID {note_id} deleted successfully"}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        connection.close()


# -------------------------------------------------------------
# STATIC FILES & FRONTEND SERVING
# -------------------------------------------------------------

# Mount the static directory to serve frontend assets (CSS, JS, images)
# We will create a folder named 'static' to keep our HTML/CSS/JS organized.
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_root():
    """
    Serves the main single-page application HTML page when users visit the root URL.
    """
    return FileResponse("static/index.html")
