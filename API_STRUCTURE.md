# Portfolio API Structure

## Overview
The frontend expects a REST API endpoint at `/api/projects` that returns an array of project objects.

## API Endpoint
```
GET /api/projects
```

## Expected Response Format
```json
[
  {
    "id": 1,
    "title": "Project Title",
    "description": "Short description (50-100 chars)",
    "longDescription": "Detailed project description with more context",
    "image": "https://example.com/project-image.jpg",
    "category": "Websites",
    "technologies": ["HTML", "CSS", "JavaScript"],
    "features": [
      "Feature 1",
      "Feature 2",
      "Feature 3"
    ],
    "github_url": "https://github.com/user/repo",
    "demo_url": "https://project-demo.com",
    "featured": true,
    "created_at": "2026-01-15"
  }
]
```

## Field Descriptions

### Required Fields
- **id** (integer): Unique identifier
- **title** (string): Project name
- **description** (string): Short description for cards
- **image** (string): URL to project thumbnail (recommended: 800x600px)
- **category** (string): Project category (e.g., "Websites", "Web Apps", "UI/UX")

### Optional Fields
- **longDescription** (string): Detailed description for modal (falls back to description if not provided)
- **technologies** (array): List of tech stack (e.g., ["React", "Node.js", "PostgreSQL"])
- **features** (array): Key features/highlights
- **github_url** (string): GitHub repository link
- **demo_url** (string): Live demo URL
- **featured** (boolean): Marks project as featured with a badge (default: false)
- **created_at** (string): Project creation date (ISO format)

## Filtering
The frontend supports client-side filtering by:
- Category (matched against `category` field)
- Technologies (matched against `technologies` array)
- Search (matches against `title` and `description`)

## Caching
- Projects are cached in localStorage under `portfolioProjectsCache`
- Cache persists until page reload
- If API fails, cached data is used as fallback
- No repeated API calls on filter/search changes (all client-side)

## Example Python/Flask Implementation

```python
@app.route('/api/projects', methods=['GET'])
def get_projects():
    projects = db.session.query(Project).all()
    return jsonify([{
        'id': p.id,
        'title': p.title,
        'description': p.description,
        'longDescription': p.long_description,
        'image': p.image_url,
        'category': p.category,
        'technologies': json.loads(p.technologies),  # stored as JSON string
        'features': json.loads(p.features) if p.features else [],
        'github_url': p.github_url,
        'demo_url': p.demo_url,
        'featured': p.featured,
        'created_at': p.created_at.isoformat()
    } for p in projects])
```

## Category and Technology Values
For proper filtering, use these standardized values:

### Categories
- Websites
- Web Apps
- Mobile Apps
- UI/UX
- Design System
- Automation
- Other

### Common Technologies
- HTML
- CSS
- JavaScript
- TypeScript
- React
- Vue
- Angular
- Node.js
- Python
- Django
- Flask
- PostgreSQL
- MongoDB
- SQLite
- GraphQL
- REST API
- Tailwind
- SASS
- And more...

## Notes
- All image URLs must be absolute (include protocol)
- Recommended image format: JPEG or WebP
- Technologies should be kept consistent (same capitalization)
- The frontend automatically handles missing optional fields gracefully
