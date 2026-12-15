"""Decode and re-encode small avatar uploads; never serve raw user bytes."""
from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
import warnings

MAX_BYTES = 5 * 1024 * 1024

def clean_avatar(upload):
    if upload.size > MAX_BYTES:
        raise ValueError('Choose an image under 5 MB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(upload) as im:
                if im.format not in ('JPEG','PNG','WEBP') or im.width * im.height > 16_000_000:
                    raise ValueError('Use a JPEG, PNG or WebP image up to 16 megapixels.')
                im = ImageOps.exif_transpose(im).convert('RGB')
                im = ImageOps.fit(im, (384,384), method=Image.Resampling.LANCZOS)
                out=BytesIO(); im.save(out, format='JPEG', quality=86, optimize=True)
                return out.getvalue()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, SyntaxError) as exc:
        raise ValueError('This image could not be safely decoded.') from exc
