# Projects Management Setup Guide

## Overview
Your portfolio now has a complete **projects management system** with:
- ✅ REST API endpoints to manage projects
- ✅ JSON file storage (easy to edit)
- ✅ Admin panel to add/edit/delete projects
- ✅ Frontend auto-displays projects from the API

---

## Quick Start

### 1. Set Your Admin Token
Before running the server, set a strong admin token:

**Windows (PowerShell):**
```powershell
$env:PORTFOLIO_ADMIN_TOKEN = 'your-super-secret-token-here'
python server.py
```

**macOS/Linux (Bash):**
```bash
export PORTFOLIO_ADMIN_TOKEN='your-super-secret-token-here'
python server.py
```

### 2. Access the Admin Panel
Once the server is running:
- Open: http://localhost:8000/projects-admin.html
- Enter your admin token
- Click "Unlock"

### 3. Add Your First Project
- Fill in project details (title, description, image, etc.)
- Add technologies using the tag input
- Click "Save Project"
- Your project appears on the portfolio automatically!

---

## File Structure
```
personal/
├── server.py              # Updated with projects API endpoints
├── projects-admin.html    # Admin panel (NEW)
├── portfolio.html         # Frontend (shows projects automatically)
├── portfolio.css          # Styling
├── API_STRUCTURE.md       # API documentation
└── data/
    └── projects.json      # Projects database (JSON file)
```

---

## API Endpoints

### GET /api/projects
Fetch all projects (public, no auth required)
```bash
curl http://localhost:8000/api/projects
```

### POST /api/projects
Create a new project (requires admin token)
```bash
curl -X POST http://localhost:8000/api/projects \
  -H "Content-Type: application/json" \
  -H "X-Admin-Token: your-token" \
  -d '{
    "title": "My Project",
    "description": "Short description",
    "category": "Web Apps",
    "image": "https://example.com/image.jpg",
    "technologies": ["React", "Node.js"],
    "github_url": "https://github.com/...",
    "demo_url": "https://demo.com",
    "featured": false
  }'
```

### PATCH /api/projects/{id}
Update a project (requires admin token)
```bash
curl -X PATCH http://localhost:8000/api/projects/1704067200000 \
  -H "Content-Type: application/json" \
  -H "X-Admin-Token: your-token" \
  -d '{ "title": "Updated Title" }'
```

### DELETE /api/projects/{id}
Delete a project (requires admin token)
```bash
curl -X DELETE http://localhost:8000/api/projects/1704067200000 \
  -H "X-Admin-Token: your-token"
```

---

## Project JSON Schema

Each project in `data/projects.json` should have:

```json
{
  "id": "1704067200000",           // Unique identifier (auto-generated)
  "title": "Project Name",          // Project title (required)
  "description": "Short desc",      // Brief description (required)
  "longDescription": "Long desc",   // Detailed description (optional)
  "image": "https://...",           // Thumbnail image URL (required)
  "category": "Web Apps",           // Category (required)
  "technologies": ["React"],        // Tech stack (optional)
  "features": ["Feature 1"],        // Key features (optional)
  "github_url": "https://...",      // GitHub link (optional)
  "demo_url": "https://...",        // Live demo link (optional)
  "featured": true,                 // Show featured badge (optional)
  "created_at": "2024-01-01T00:00:00Z"  // Creation timestamp (optional)
}
```

---

## Editing Projects Manually

You can also edit `data/projects.json` directly in VS Code:

1. Open `data/projects.json`
2. Add, edit, or remove projects
3. Save the file
4. Refresh your portfolio website
5. Projects update automatically!

---

## Admin Panel Features

### Add New Project
- Fill the form and click "Save Project"
- Automatically generates a unique ID

### Edit Existing Project
- Click on a project in the "Your Projects" list
- Update any fields
- Click "Save Project" to update

### Delete a Project
- Edit the project (select it from list)
- The form shows a "Delete" option (or delete via API)

### Tag Management (Technologies & Features)
- Type in the input field and press Enter
- Click the × button to remove a tag

---

## Frontend Integration

Your `portfolio.html` now:
1. ✅ Loads projects from `/api/projects`
2. ✅ Displays them in a beautiful grid
3. ✅ Shows the correct project count in the hero metric
4. ✅ Allows filtering and searching
5. ✅ Opens modal with full project details

---

## Customization

### Categories
Edit categories in `projects-admin.html`:
```html
<select id="projectCategory">
  <option value="Websites">Websites</option>
  <option value="Web Apps">Web Apps</option>
  <option value="Mobile Apps">Mobile Apps</option>
  <!-- Add more categories -->
</select>
```

### Cache Duration
Projects are cached in the browser. To clear cache:
- Open DevTools (F12)
- Application → Local Storage
- Find `portfolioProjectsCache` and delete it

---

## Troubleshooting

**Q: Admin token not working?**
- Make sure you set the token BEFORE starting the server
- Use the exact same token in both the backend and admin panel

**Q: Projects not showing on portfolio?**
- Check that server is running: http://localhost:8000/api/projects
- Open DevTools console to see any errors
- Make sure `data/projects.json` exists

**Q: Can't edit projects.json directly?**
- Close the admin panel first
- Edit the file in VS Code
- Save and refresh your portfolio

**Q: Image not loading?**
- Use absolute URLs (http://... or https://...)
- Test the image URL in a browser first

---

## Summary

1. **Backend**: REST API with authentication
2. **Storage**: JSON file (easy to edit)
3. **Admin Panel**: User-friendly interface
4. **Frontend**: Auto-displays from API with search/filter/modal

Everything is connected! 🎉

---

## Next Steps

- Add your own projects via the admin panel
- Customize categories to match your portfolio
- Share your portfolio link!
- Update projects anytime from the admin panel
