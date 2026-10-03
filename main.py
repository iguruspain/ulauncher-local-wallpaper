import os
import glob
import subprocess
import shlex
import logging
from PIL import Image

from ulauncher.api.client.Extension import Extension
from ulauncher.api.client.EventListener import EventListener
from ulauncher.api.shared.event import KeywordQueryEvent, ItemEnterEvent
from ulauncher.api.shared.item.ExtensionResultItem import ExtensionResultItem
from ulauncher.api.shared.action.RenderResultListAction import RenderResultListAction
from ulauncher.api.shared.action.ExtensionCustomAction import ExtensionCustomAction
from ulauncher.api.shared.action.HideWindowAction import HideWindowAction

logger = logging.getLogger(__name__)

CACHE_DIR = os.path.expanduser("~/.cache/ulauncher-local-wallpaper")


def generate_thumbnail(image_path, cache_dir, size=(256, 256)):
    """Generate a thumbnail for the image if it doesn't exist."""
    os.makedirs(cache_dir, exist_ok=True)
    
    # Use the absolute path hash + filename as the cache key to prevent collisions
    import hashlib
    file_hash = hashlib.md5(image_path.encode('utf-8')).hexdigest()
    basename = os.path.basename(image_path)
    thumb_name = f"{file_hash}_{basename}"
    thumb_path = os.path.join(cache_dir, thumb_name)
    
    thumb_jpg = thumb_path + ".jpg"
    
    # Generate thumbnail if it doesn't exist or is older than original
    if not os.path.exists(thumb_jpg) or os.path.getmtime(image_path) > os.path.getmtime(thumb_jpg):
        try:
            with Image.open(image_path) as img:
                # Ensure we only use the first frame if it's an animated GIF
                if getattr(img, "is_animated", False):
                    img.seek(0)
                
                # Convert to RGBA first if it has a P palette (common in GIFs) or Alpha channel
                # Then put a solid background to avoid black artifacts and finally to RGB.
                if img.mode in ('RGBA', 'LA', 'P') or 'transparency' in img.info:
                    img = img.convert('RGBA')
                    # Create black background (or preferred color) for transparent areas
                    bg = Image.new('RGB', img.size, (0, 0, 0))
                    # Paste using alpha as mask
                    bg.paste(img, mask=img.getchannel('A'))
                    img = bg
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Now generate the thumbnail on the converted image
                img.thumbnail(size)
                
                # Save as JPEG
                img.save(thumb_jpg, "JPEG")
                return thumb_jpg
        except Exception as e:
            logger.error(f"Failed to generate thumbnail for {image_path}: {e}")
            return None
    return thumb_jpg


def set_wallpaper(image_path, desktop_env):
    """Set the wallpaper based on the desktop environment."""
    if desktop_env == "Hyprland":
        subprocess.run(['hyprctl', 'hyprpaper', 'preload', image_path], check=False)
        subprocess.run(['hyprctl', 'hyprpaper', 'wallpaper', f',{image_path}'], check=False)
    elif desktop_env == "Sway":
        subprocess.run(['swaymsg', 'output', '*', 'bg', image_path, 'fill'], check=False)
    elif desktop_env == "i3 (with feh)":
        subprocess.run(['feh', '--bg-fill', image_path], check=False)
    elif desktop_env == "GNOME":
        img_uri = f"file://{image_path}"
        subprocess.run(['gsettings', 'set', 'org.gnome.desktop.background', 'picture-uri', img_uri], check=False)
        subprocess.run(['gsettings', 'set', 'org.gnome.desktop.background', 'picture-uri-dark', img_uri], check=False)
    elif desktop_env == "KDE Plasma":
        script = f"""
        var allDesktops = desktops();
        for (i=0;i<allDesktops.length;i++) {{
            d = allDesktops[i];
            d.wallpaperPlugin = 'org.kde.image';
            d.currentConfigGroup = Array('Wallpaper', 'org.kde.image', 'General');
            d.writeConfig('Image', 'file://{image_path}');
        }}
        """
        subprocess.run(['qdbus6', 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript', script], check=False)


class KeywordQueryEventListener(EventListener):
    def on_event(self, event, extension):
        query = event.get_argument() or ""
        query = query.lower()

        wallpaper_dir = os.path.expanduser(extension.preferences.get("wallpaper_dir", ""))
        limit = int(extension.preferences.get("result_limit", "10"))
        
        logger.info(f"LocalWallpaperExtension: Triggered search with query: '{query}'")
        logger.info(f"LocalWallpaperExtension: Checking directory: {wallpaper_dir}")
        
        if not os.path.isdir(wallpaper_dir):
            logger.warning(f"LocalWallpaperExtension: Directory does not exist or is not a dir: {wallpaper_dir}")
            return RenderResultListAction([
                ExtensionResultItem(
                    icon='images/icon.png',
                    name='Invalid Wallpaper Directory',
                    description=f'The directory {wallpaper_dir} does not exist.',
                    on_enter=HideWindowAction()
                )
            ])

        # Supported image extensions
        extensions = ('*.png', '*.jpg', '*.jpeg', '*.webp', '*.bmp', '*.gif')
        images = []
        for ext in extensions:
            images.extend(glob.glob(os.path.join(wallpaper_dir, ext)))
            images.extend(glob.glob(os.path.join(wallpaper_dir, ext.upper())))
            
        # Remove duplicates from uppercase/lowercase globbing on case-insensitive filesystems
        images = list(set(images))
        logger.info(f"LocalWallpaperExtension: Found {len(images)} images in directory.")
        
        # Filter images by query
        filtered_images = []
        for img in images:
            basename = os.path.basename(img).lower()
            if query in basename:
                filtered_images.append(img)
                
        # Sort alphabetically
        filtered_images.sort()
        
        # Limit results
        filtered_images = filtered_images[:limit]
        
        if not filtered_images:
            return RenderResultListAction([
                ExtensionResultItem(
                    icon='images/icon.png',
                    name='No wallpapers found',
                    description=f'Could not find matching wallpapers in {wallpaper_dir}',
                    on_enter=HideWindowAction()
                )
            ])

        items = []
        for img_path in filtered_images:
            thumb_path = generate_thumbnail(img_path, CACHE_DIR)
            icon_path = thumb_path if thumb_path else 'images/icon.png'
            name = os.path.basename(img_path)
            
            items.append(ExtensionResultItem(
                icon=icon_path,
                name=name,
                description=img_path,
                on_enter=ExtensionCustomAction({
                    'action': 'set_wallpaper',
                    'path': img_path
                })
            ))
            
        return RenderResultListAction(items)


class ItemEnterEventListener(EventListener):
    def on_event(self, event, extension):
        data = event.get_data()
        
        if data.get('action') == 'set_wallpaper':
            image_path = data.get('path')
            desktop_env = extension.preferences.get("desktop_environment")
            custom_command = extension.preferences.get("command", "")
            
            # 1. Set the wallpaper
            set_wallpaper(image_path, desktop_env)
            
            # 2. Execute custom command if present
            if custom_command:
                # If the user provided a %s placeholder, replace it with a
                # shell-escaped image path. Otherwise append the path.
                if "%s" in custom_command:
                    cmd_to_run = custom_command.replace("%s", shlex.quote(image_path))
                else:
                    cmd_to_run = f"{custom_command} {shlex.quote(image_path)}"
                # Use shell=True so the user can use pipes, bash scripts, etc.
                subprocess.Popen(cmd_to_run, shell=True)
                
        return HideWindowAction()


class LocalWallpaperExtension(Extension):
    def __init__(self):
        super(LocalWallpaperExtension, self).__init__()
        self.subscribe(KeywordQueryEvent, KeywordQueryEventListener())
        self.subscribe(ItemEnterEvent, ItemEnterEventListener())


if __name__ == '__main__':
    LocalWallpaperExtension().run()
