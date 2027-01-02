# CineWave redesign prompt
Upgrade my Flask + SQLite movie booking app (app.py, static/index.html) without breaking booking, cancellation, QR tickets or admin CRUD.
1. Cinematic landing page: hero with featured poster, popular carousel, coming soon, searchable movie grid, footer.
2. Login and Create Account (name, email, mobile, password, confirm) with validation, show password, remember me, forgot password.
3. Admin dashboard: totals, recent bookings, popular movies, revenue chart, movie table with poster, release date and status, user management.
4. Edit (blue), Delete (red, with confirmation) and Add Poster (purple) icon buttons with tooltips and aria-labels; poster preview and placeholder.
5. Saved dark/light theme. Purple #7C3AED, blue #2563EB, pink #EC4899, background #0B0B12.
6. Responsive on mobile, tablet and desktop, with subtle animations. No dead buttons and no TMDB disclaimer text.
Analyse the existing code first, change only what is needed, then test every page.
