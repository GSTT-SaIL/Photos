<p align="center">
	<img src="Thumb.png" alt="Grid of SaIL photos" width="240">
</p>

# SaIL Photos

The shared stock photo library for SaIL apps. Apps load the list of photos from
this repo instead of keeping their own copies.

Browse and download: **https://gstt-sail.github.io/Photos/**

## Using the photos in an app

Fetch the list:

```js
const BASE = "https://gstt-sail.github.io/Photos/";
const { photos } = await (await fetch(BASE + "photos.json")).json();
const usable = photos.filter(p => !p.retired);
```

Each photo looks like this:

```json
{
  "id": "photo-03",
  "src": "photos/3.jpg",
  "thumb": "thumbs/3.jpg",
  "width": 2048, "height": 1536,
  "thumbWidth": 600, "thumbHeight": 450,
  "alt": "Theatre team in scrubs around a patient on the operating table",
  "credit": "",
  "usage": "public"
}
```

- Show `BASE + thumb` in a selector, and use `BASE + src` once a photo is picked.
- Save the photo's **`id`** in your app, not its path. Ids never change.
- **`usage`** is `public` (fine for anything) or `internal` (staff and learner
  material only, not external marketing or public listings). Apps that make
  public material, such as Eventbrite images, should only offer `public` photos.
- **`focus`** (optional) is where to centre a crop, as `[x, y]` from 0 to 1.
  Use it as CSS `object-position`, or when cropping on a canvas.
- Use `alt` as the image's alt text.

### Drawing a photo onto a canvas (flyers, exports)

GitHub Pages allows other sites to use these images, so a canvas stays
exportable as long as you load the image like this:

```js
const img = new Image();
img.crossOrigin = "anonymous";
img.src = BASE + photo.src;
```

## Adding photos

1. Put the full-size photo straight in `photos/` (no sub-folders), with a
   file name that isn't already used.
2. Push to `main`.

The GitHub Action then resizes it to 2048 px on the long edge, compresses it,
makes a thumbnail, gives it an id and adds it to `photos.json`, and publishes the
site. Afterwards, edit its `alt`, `credit`, `usage` and `focus` in `photos.json`
and push again.

To do the same on your own computer: `pip install pillow`, then
`python tools/build.py`.

## Rules

- **Never rename or delete a photo.** Apps and saved work point at it. To take
  one out of the selectors, set `"retired": true` in `photos.json` and leave
  the file where it is. The build stops with an error if a listed file is missing.
- The `ITP_Image_*` photos are from the NHS Learning Hub *Collection of Diverse
  Images* (photography: James Blake, Visual Flow Studio). They are for internal
  use to promote inclusive practice only, so they are marked `internal`.

## One-time setup

In the repo's **Settings → Pages**, set **Source** to **GitHub Actions**.
