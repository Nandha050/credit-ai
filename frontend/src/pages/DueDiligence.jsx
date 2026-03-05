import React, { useState } from 'react';
import { FileSearch, Plus, Trash2, Save } from 'lucide-react';
import { createNote } from '../services/api';

const CATEGORIES = ['management', 'market', 'financial', 'legal', 'operational', 'other'];

export default function DueDiligence() {
  const [notes, setNotes] = useState([
    {
      id: '1',
      author: 'Ravi Kumar',
      category: 'management',
      content:
        'Promoter has 18 years of experience in the steel industry. Previous venture was successfully exited. No adverse CIBIL remarks.',
      created_at: '2025-12-01T10:30:00Z',
    },
    {
      id: '2',
      author: 'Priya Singh',
      category: 'financial',
      content:
        'Verified bank statements show consistent cash inflows. Operating account shows healthy average monthly balance of ₹1.2 Cr.',
      created_at: '2025-12-02T14:15:00Z',
    },
  ]);

  const [newNote, setNewNote] = useState({ author: '', category: 'other', content: '' });
  const [showForm, setShowForm] = useState(false);

  const handleAdd = async () => {
    if (!newNote.content.trim()) return;
    const note = {
      id: Date.now().toString(),
      ...newNote,
      created_at: new Date().toISOString(),
    };
    setNotes((prev) => [note, ...prev]);
    setNewNote({ author: '', category: 'other', content: '' });
    setShowForm(false);

    // Also persist via API (fire-and-forget for demo)
    try {
      await createNote({
        company_id: '00000000-0000-0000-0000-000000000000',
        ...newNote,
      });
    } catch {
      // Silently handle — offline mode
    }
  };

  const handleDelete = (id) => {
    setNotes((prev) => prev.filter((n) => n.id !== id));
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <FileSearch className="w-7 h-7 text-primary-600" />
          <h1 className="text-2xl font-bold text-gray-900">Due Diligence Notes</h1>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors text-sm font-medium"
        >
          <Plus className="w-4 h-4" /> Add Note
        </button>
      </div>

      {/* Add note form */}
      {showForm && (
        <div className="bg-white rounded-xl shadow p-6 mb-6 border-l-4 border-primary-500">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">New Observation</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Author</label>
              <input
                type="text"
                value={newNote.author}
                onChange={(e) => setNewNote({ ...newNote, author: e.target.value })}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="Your name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
              <select
                value={newNote.category}
                onChange={(e) => setNewNote({ ...newNote, category: e.target.value })}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c.charAt(0).toUpperCase() + c.slice(1)}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-1">Observation</label>
            <textarea
              value={newNote.content}
              onChange={(e) => setNewNote({ ...newNote, content: e.target.value })}
              rows={4}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="Enter your qualitative observation about the company, management, or market..."
            />
          </div>
          <div className="flex gap-3">
            <button
              onClick={handleAdd}
              disabled={!newNote.content.trim()}
              className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 text-sm font-medium"
            >
              <Save className="w-4 h-4" /> Save Note
            </button>
            <button
              onClick={() => setShowForm(false)}
              className="px-4 py-2 bg-gray-100 text-gray-600 rounded-lg hover:bg-gray-200 text-sm"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Notes list */}
      <div className="space-y-4">
        {notes.map((note) => (
          <div key={note.id} className="bg-white rounded-xl shadow p-5 card-hover">
            <div className="flex items-start justify-between mb-2">
              <div className="flex items-center gap-2">
                <span className="text-xs bg-primary-100 text-primary-700 px-2 py-0.5 rounded-full font-medium">
                  {note.category}
                </span>
                <span className="text-xs text-gray-500">
                  by {note.author || 'Anonymous'} •{' '}
                  {new Date(note.created_at).toLocaleDateString('en-IN', {
                    day: 'numeric',
                    month: 'short',
                    year: 'numeric',
                  })}
                </span>
              </div>
              <button
                onClick={() => handleDelete(note.id)}
                className="text-gray-400 hover:text-red-500 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
            <p className="text-sm text-gray-700 leading-relaxed">{note.content}</p>
          </div>
        ))}

        {notes.length === 0 && (
          <div className="text-center py-12 text-gray-400">
            <FileSearch className="w-12 h-12 mx-auto mb-3" />
            <p>No due diligence notes yet. Click "Add Note" to begin.</p>
          </div>
        )}
      </div>
    </div>
  );
}
