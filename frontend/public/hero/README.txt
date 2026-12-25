HERO PHOTOS (up to 5, crossfade, pause on hover, off with reduced motion)
1. Put portrait photos in this folder (about 1200x1500, WebP or JPG, under ~250 KB each).
2. List them in photos.json, in order:
   [ { "src": "/hero/hero.jpg", "alt": "Describe the photo",
       "credit": { "text": "Photo: Name, CC BY 4.0", "href": "https://link-to-source" } } ]
   "credit" is optional (leave it out for photos you own). The footer shows the credit of the photo currently on screen.
3. Files that fail to load are skipped. If none load, one credited Wikimedia photo is tried, then the brand panel.
Only use photos you own or whose licence allows commercial use, and fill "credit" when the licence requires it.

Optional "srcSet" per photo for responsive sizes, e.g. "srcSet": "/hero/a-600.webp 600w, /hero/a-1200.webp 1200w" (src stays the 1200 px file).
