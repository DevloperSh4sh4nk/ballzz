# Soccer Game - Online Multiplayer

An exciting soccer game with quiz elements, built with Pygame and deployable to the web!

## Features

- ⚽ Realistic soccer gameplay with physics
- 🧠 Quiz questions during penalty shootouts
- 🎮 Multiple difficulty levels
- 🎵 Sound effects and music
- 🏆 Leaderboard system
- 🎨 Beautiful FIFA-style UI
- 🌐 Playable in any web browser

## Quick Start - Local Development

1. **Install Python 3.8+** if you haven't already
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the game locally:**
   ```bash
   python game.py
   ```

## Deploy to Web - Multiple Options

### Option 1: Deploy with Pygbag (Recommended)

Pygbag allows you to run Pygame games directly in web browsers.

1. **Install pygbag:**
   ```bash
   pip install pygbag
   ```

2. **Build for web:**
   ```bash
   pygbag --app-name "Soccer Game" --title "Soccer Game" web_main.py
   ```

3. **Deploy to GitHub Pages:**
   ```bash
   # Create a new repository on GitHub
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/yourusername/soccer-game.git
   git push -u origin main
   
   # Enable GitHub Pages in repository settings
   # Set source to "Deploy from a branch" and select "gh-pages" branch
   ```

### Option 2: Deploy to Netlify

1. **Build the web version:**
   ```bash
   pygbag --app-name "Soccer Game" --title "Soccer Game" web_main.py
   ```

2. **Deploy to Netlify:**
   - Go to [netlify.com](https://netlify.com)
   - Drag and drop the `web` folder from the pygbag output
   - Your game will be live at a Netlify URL

### Option 3: Deploy to Vercel

1. **Create a vercel.json file:**
   ```json
   {
     "version": 2,
     "builds": [
       {
         "src": "web/**",
         "use": "@vercel/static"
       }
     ],
     "routes": [
       {
         "src": "/(.*)",
         "dest": "/web/$1"
       }
     ]
   }
   ```

2. **Deploy:**
   ```bash
   npm i -g vercel
   vercel
   ```

### Option 4: Deploy to itch.io

1. **Build for web:**
   ```bash
   pygbag --app-name "Soccer Game" --title "Soccer Game" web_main.py
   ```

2. **Upload to itch.io:**
   - Go to [itch.io](https://itch.io)
   - Create a new project
   - Upload the contents of the `web` folder
   - Set the game type to "HTML"

## Game Controls

- **Arrow Keys / WASD:** Move player
- **Space:** Kick/pass ball
- **Tab:** Switch between players
- **P:** Pause game
- **ESC:** Return to menu

## Customization

### Changing Game Settings

Edit the constants at the top of `game.py`:
- `SCREEN_WIDTH` and `SCREEN_HEIGHT`: Game resolution
- `FPS`: Frames per second
- `TEAM_A_COLOR` and `TEAM_B_COLOR`: Team colors

### Adding New Assets

1. Place new images in the project directory
2. Update the `LOGO_FILES` list in `game.py`
3. Reference them in the `load_media()` method

## Troubleshooting

### Common Issues

1. **Game won't start:**
   - Make sure you have Python 3.8+ installed
   - Install dependencies: `pip install -r requirements.txt`

2. **Web version not working:**
   - Check browser console for errors
   - Ensure all assets are in the correct location
   - Try a different browser (Chrome recommended)

3. **Performance issues:**
   - Reduce `FPS` in game.py
   - Lower screen resolution
   - Close other browser tabs

### Browser Compatibility

- ✅ Chrome (recommended)
- ✅ Firefox
- ✅ Safari
- ✅ Edge
- ❌ Internet Explorer (not supported)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

If you encounter any issues:
1. Check the troubleshooting section above
2. Search existing issues on GitHub
3. Create a new issue with detailed information

## Credits

- Game assets: Kenney (kenney.nl)
- Fonts: Google Fonts
- Sound effects: Various sources (see individual files)

---

**Enjoy playing Soccer Game online! ⚽🎮** 