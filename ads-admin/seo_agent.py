#!/usr/bin/env python3
"""1QTools Auto SEO Agent (by 1QUANT).

Runs inside the secret 1QTools Admin and on a daily systemd timer.
What it really does, on every run:
  1. Audits every 1QTools page (title/description length + uniqueness,
     canonical, H1, schema JSON-LD, Open Graph, word count, internal links
     and broken /tools/ link targets, sitemap coverage).
  2. Auto-fixes by regenerating all SEO pages from the live tool list:
     unique titles/descriptions, rich unique content per tool, FAQ + HowTo +
     SoftwareApplication + Breadcrumb schema, smart internal linking
     (keyword-overlap related tools), visible breadcrumbs, asset cache-hash
     versioning, sitemap.xml with real lastmod dates.
  3. Publishes Google/Bing site-verification meta tags pasted in Admin.
  4. Pings IndexNow (Bing/Yandex/DuckDuckGo...) with changed URLs.
  5. Saves a scored report (JSON) shown in Admin.

Honest limits: no paid AI/SEO API is used; content is generated on-server
from each tool's real data. Google ranking/indexing is Google's decision —
the owner should still submit the sitemap in Google Search Console.
Only /var/www/quanttools SEO pages are touched. AdSense slot files, ads.txt,
app.js, style.css, vendor/ and other projects are never modified.
"""
import datetime, hashlib, html, json, os, pathlib, re, secrets, shutil
import urllib.parse, urllib.request

BASE = "https://1qtools.com"
ORG = "https://1quant.dev"
DATA = pathlib.Path(os.environ.get("ADS_DATA", "/opt/quanttools-ads"))
WEB = pathlib.Path(os.environ.get("ADS_WEB", "/var/www/quanttools"))
TEMPLATE = pathlib.Path(os.environ.get("SEO_TEMPLATE", str(DATA / "seo-template.html")))
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DEFAULT_CFG = {"auto": True, "autofix": True, "indexnow": True,
               "google_verification": "", "bing_verification": ""}

CAT_META = {
 "image": dict(
   intro="Image tools for everyday photo work — compress, resize, convert, crop and enhance pictures for websites, social media, documents and online forms, without installing software.",
   uses=["Reduce photo size before uploading to a website, form or marketplace listing",
         "Prepare images in the exact size and format a platform asks for",
         "Clean up personal photos privately, with no upload to any server"],
   tips=["Keep a copy of the original photo before editing.",
         "For websites, WebP usually gives the smallest file at the same quality.",
         "Resize first, then compress — the result is smaller and sharper."],
   steps=["Choose or drop your image into the tool above.",
          "Pick the size, format or effect options you need.",
          "Preview the result, then download the finished image."]),
 "pdf": dict(
   intro="PDF tools to merge, split, rotate and read PDF documents in your browser — handy for office documents, study material, invoices and government or bank forms.",
   uses=["Combine scanned pages or documents into one PDF for submission",
         "Extract only the pages you need from a long PDF",
         "Fix sideways scanned pages before sharing or printing"],
   tips=["Check page order before merging important documents.",
         "Keep the original PDF until you have verified the new file opens correctly.",
         "For very large PDFs, work on Wi-Fi and a desktop browser for speed."],
   steps=["Choose your PDF file (or files) in the tool above.",
          "Select pages, order or rotation options.",
          "Download the new PDF and verify it opens correctly."]),
 "video": dict(
   intro="Video tools to shrink, trim and grab thumbnails from videos directly in your browser — useful for WhatsApp sharing, social media uploads and saving storage space.",
   uses=["Shrink a large video before sending it on WhatsApp or email",
         "Cut the best clip out of a long recording",
         "Extract a sharp thumbnail frame for a reel or video post"],
   tips=["Shorter, lower-resolution clips compress much faster.",
         "Processing happens in real time in your browser, so keep the tab open.",
         "Downloaded videos are WebM, which plays in modern browsers and most players."],
   steps=["Choose your video file in the tool above.",
          "Set resolution, bitrate or start/end time.",
          "Let it process, then download the result."]),
 "audio": dict(
   intro="Audio tools to trim, convert, compress and record sound in your browser — for ringtones, voice notes, podcasts and smaller audio files.",
   uses=["Make a ringtone from your favourite part of a song",
         "Convert recordings to a format every device can play",
         "Shrink audio files before sharing them"],
   tips=["Trim silence from the start and end for a cleaner clip.",
         "Mono audio is much smaller and fine for voice recordings.",
         "Use headphones while recording to avoid echo."],
   steps=["Choose your audio file, or allow microphone access to record.",
          "Set trim points or conversion options.",
          "Preview and download the finished audio."]),
 "ai": dict(
   intro="AI and smart tools that run on your own device — real on-device AI (chat model, background cutout, OCR) plus smart analysis tools for summaries, sentiment, keywords and writing, with your data staying private.",
   uses=["Draft emails, captions and messages faster with smart help",
         "Understand long articles and documents in seconds",
         "Extract text from photos and screenshots without typing"],
   tips=["Tools labelled AI use a real model on your device; smart tools use fast on-device analysis.",
         "Always review generated output before sending or publishing it.",
         "On-device processing keeps your text private — nothing is sent to a server, except speech recognition which may use your browser's online service."],
   steps=["Type or paste your text, or add your image or voice input.",
          "Choose the options you need and run the tool.",
          "Review the result, then copy or download it."]),
 "text": dict(
   intro="Text tools for writers, students and developers — count words, change case, clean lists, generate secure passwords and format text in seconds.",
   uses=["Check essay, article or caption length before publishing",
         "Clean copied lists and remove duplicate lines",
         "Generate strong passwords and unique IDs safely on your device"],
   tips=["Paste plain text for the most accurate counts.",
         "Use a unique password for every account.",
         "Keep a backup of long text before bulk find-and-replace."],
   steps=["Paste or type your text into the tool above.",
          "Choose the options you need.",
          "Copy or download the processed text."]),
 "business": dict(
   intro="Business tools for shops, freelancers and job seekers — professional invoices with GST, smart resumes, digital signatures and website listing helpers, ready to download as PDF or PNG.",
   uses=["Create a GST invoice for a customer in under a minute",
         "Build a professional, ATS-friendly resume with smart writing help",
         "Add your signature to documents without printing and scanning"],
   tips=["Double-check GST numbers, amounts and totals before sending an invoice.",
         "Tailor your resume keywords to each job description.",
         "Use a transparent PNG signature so it sits cleanly on any document."],
   steps=["Fill in your details in the tool above.",
          "Preview the design and adjust options or template.",
          "Download the finished PDF or PNG."]),
 "dev": dict(
   intro="Developer tools for everyday coding tasks — QR codes, barcodes, JSON formatting, encoding, hashing and color conversion, all instant and private.",
   uses=["Generate QR codes and barcodes for products, menus and links",
         "Format and validate JSON while debugging an API",
         "Encode, decode and hash text without sending it to a server"],
   tips=["Test QR codes and barcodes with a phone before printing.",
         "Hashes are one-way — keep the original text safe.",
         "Minified JSON is smaller for APIs; formatted JSON is easier to read."],
   steps=["Enter your text, link or data in the tool above.",
          "Choose format and options.",
          "Copy the result or download it as a file."]),
 "calc": dict(
   intro="Free calculators for money, health and daily life — GST, EMI, percentage, BMI, age and unit conversions with instant, clear results. Made for India.",
   uses=["Work out GST, discounts and loan EMIs before you buy",
         "Convert units for travel, cooking, fitness and work",
         "Check BMI and exact age in seconds"],
   tips=["For loans, compare total interest — not just the monthly EMI.",
         "GST results show CGST and SGST split for intra-state billing.",
         "BMI is a guide only; consult a doctor for health decisions."],
   steps=["Enter your numbers in the calculator above.",
          "Adjust the options if needed — results update instantly.",
          "Copy or note the result."]),
}

# Per-tool SEO content: every tool page gets its own about/uses/tips/steps/FAQ
# (no category boilerplate repeated across pages).
# id: (about, [uses], [tips], [steps], (faq_q, faq_a))
TOOL_CONTENT = {
"aichat": ("AI Chat combines an instant built-in assistant for writing, maths and everyday questions with an optional real AI language model (SmolLM2) that downloads once and then runs fully on your device.",
 ["Draft emails, applications, captions and messages in seconds",
  "Calculate GST, EMI, BMI and percentages by just asking",
  "Get summaries, grammar fixes and business ideas privately"],
 ["Instant mode is rule-based help; load the AI model for open-ended chat.",
  "Use Wi-Fi for the one-time ~140 MB model download; it is cached after that.",
  "A small on-device model can make mistakes — verify important facts."],
 ["Type your question or tap a suggestion.",
  "For open-ended chat, tap Load AI Model once.",
  "Copy any answer with the copy button."],
 ("Is AI Chat really private?", "Yes. Instant answers are generated on your device, and the optional SmolLM2 model also runs locally after its one-time download. Your messages are not sent to a server.")),
"compress": ("Image Compressor shrinks JPG, PNG and WebP photos with a quality slider, so pictures upload faster to websites, forms and marketplaces while staying sharp.",
 ["Reduce photo size for online forms with strict KB limits",
  "Speed up a website or blog by compressing banner images",
  "Send smaller photos on WhatsApp and email without losing clarity"],
 ["Quality around 70–80% usually looks identical at a much smaller size.",
  "Resize very large photos first, then compress for the smallest result.",
  "WebP output is typically smaller than JPG at the same quality."],
 ["Drop or choose your JPG, PNG or WebP image.",
  "Move the quality slider and watch the new size.",
  "Download the compressed image."],
 ("How much smaller will my image get?", "It depends on the photo — camera JPGs often shrink 60–90% at quality 75 with no visible difference. The tool shows the exact new size before you download.")),
"resize": ("Image Resizer changes a photo to exact pixel dimensions or a percentage, ideal for profile pictures, thumbnails and document uploads with fixed size rules.",
 ["Make a 413×531 px passport-style photo for online forms",
  "Create exact-size thumbnails for YouTube, blogs and shops",
  "Shrink a huge camera photo before emailing it"],
 ["Keep aspect ratio locked unless you truly need a stretched image.",
  "For print, 300 DPI matters — a 4×6 inch print needs about 1200×1800 px.",
  "Downscaling stays sharp; upscaling beyond the original gets blurry."],
 ["Choose your image.",
  "Enter width and height in pixels, or a percentage.",
  "Download the resized image."],
 ("Will resizing reduce quality?", "Making an image smaller keeps it sharp. Making it much larger than the original can look soft, because no tool can invent detail that was never captured.")),
"convert": ("Image Converter switches pictures between JPG, PNG and WebP instantly — for example when a form accepts only JPG or a website needs lighter WebP files.",
 ["Convert PNG screenshots to JPG for smaller uploads",
  "Turn JPG logos into PNG for documents and slides",
  "Create WebP images for a faster website"],
 ["PNG keeps transparency; JPG does not — transparent areas become white.",
  "For photos JPG/WebP is smaller; for logos and text PNG stays crisp.",
  "Converting JPG to PNG does not add quality back."],
 ["Choose your image.",
  "Pick the target format and quality.",
  "Download the converted file."],
 ("Which format should I choose?", "JPG for photos, PNG for logos, screenshots and transparency, and WebP when you want the smallest size for the web.")),
"crop": ("Image Cropper cuts a photo to a free area or preset ratios like 1:1 square and 16:9 widescreen, perfect for profile pictures and social posts.",
 ["Crop a square DP for WhatsApp, Instagram or LinkedIn",
  "Make a 16:9 thumbnail from a phone photo",
  "Remove unwanted edges or people from a picture"],
 ["Crop before compressing — fewer pixels means a smaller file.",
  "Use the 1:1 preset for profile pictures to avoid platform auto-crops.",
  "Keep the subject away from the very edge so nothing important is cut."],
 ["Choose your image.",
  "Drag the crop box or pick a preset ratio.",
  "Download the cropped image."],
 ("What crop ratio do I need for Instagram?", "1:1 for square posts, 4:5 for portrait posts, 16:9 for landscape, and 9:16 for reels and stories.")),
"rotate": ("Rotate & Flip Image turns a photo by 90° steps or mirrors it horizontally and vertically — the quick fix for sideways scans and selfies.",
 ["Fix a sideways scanned document or photo",
  "Mirror a selfie so text on a T-shirt reads correctly",
  "Flip a design for printing transfers"],
 ["Rotating 90° twice equals 180° — use it for upside-down scans.",
  "Flipping does not reduce quality; pixels are only rearranged.",
  "For a slightly tilted horizon, use Photo Effects or the cropper instead."],
 ["Choose your image.",
  "Tap rotate left/right or flip horizontal/vertical.",
  "Download the corrected image."],
 ("Does rotating reduce image quality?", "No. Rotation and flipping only rearrange pixels, and the download is saved at high quality.")),
"effects": ("Photo Effects adjusts brightness, contrast, saturation, blur, grayscale, sepia and more with live sliders — a quick photo editor without installing an app.",
 ["Brighten a dark indoor photo before sharing",
  "Make a black-and-white or sepia version for a poster",
  "Blur a background or a number plate for privacy"],
 ["Small slider moves look natural; extreme values look filtered.",
  "Raise contrast slightly after brightening to avoid a washed-out look.",
  "Grayscale plus high contrast makes documents easier to read."],
 ["Choose your photo.",
  "Move the effect sliders and preview live.",
  "Download the edited photo."],
 ("Can I undo an effect?", "Yes — move the slider back or reset. Your original file on your device is never changed.")),
"img2pdf": ("Image to PDF combines one or many JPG/PNG images into a single PDF — the standard way to submit scanned documents, homework and ID copies.",
 ["Merge scanned pages into one PDF for a job application",
  "Turn homework photos into a single PDF for submission",
  "Combine receipts into one PDF for expenses"],
 ["Add images in page order; you can reorder before creating the PDF.",
  "Straight, well-lit photos make the most readable PDFs.",
  "Compress large photos first if the PDF must stay under a size limit."],
 ["Add one or more images.",
  "Arrange the page order.",
  "Download the combined PDF."],
 ("How many images can I add?", "As many as your device memory allows — dozens of phone photos work fine. Very large sets are faster on desktop.")),
"favicon": ("Favicon Generator creates 16, 32, 48, 180 and 512 px website icons from any image, covering browser tabs, bookmarks and phone home screens.",
 ["Make a favicon for a new website or blog",
  "Create an Apple touch icon for iPhone home screens",
  "Generate a 512 px icon for a PWA manifest"],
 ["Start from a simple, bold logo — tiny details disappear at 16 px.",
  "A square source image gives the cleanest result.",
  "Check the 16 px preview: if you cannot recognise it, simplify the logo."],
 ["Upload your logo or image.",
  "Preview every icon size.",
  "Download the icon set."],
 ("Which favicon sizes do I need?", "16 and 32 px for browser tabs, 180 px for Apple devices, and 512 px for Android/PWA. This tool generates all of them at once.")),
"palette": ("Color Palette Extractor pulls the dominant colors out of any image as HEX codes, so designers can match a website, poster or brand to a photo.",
 ["Get brand colors from a logo or product photo",
  "Match a presentation theme to a hero image",
  "Find HEX codes for CSS from a design screenshot"],
 ["Click a color to copy its HEX code.",
  "Fewer colors give a cleaner palette for design work.",
  "Test text contrast before using palette colors for headings."],
 ["Choose an image.",
  "Pick how many colors to extract.",
  "Copy the HEX codes you like."],
 ("What is a HEX color code?", "A six-digit code like #2563EB that uniquely identifies a color in CSS, design tools and documents.")),
"imginfo": ("Image Info & Metadata Remover shows a photo's size, dimensions and EXIF details, then downloads a clean copy with location and camera metadata stripped out.",
 ["Check where a photo was taken before sharing it",
  "Remove GPS location from photos posted publicly",
  "Verify image dimensions for a form or print"],
 ["Phones often embed GPS coordinates — remove them before posting publicly.",
  "The clean copy keeps the same picture quality.",
  "Metadata removal also drops camera model and timestamps."],
 ["Choose your image.",
  "Read its details and metadata.",
  "Download the clean copy without metadata."],
 ("What metadata do photos contain?", "Often the camera/phone model, date and time, settings, and sometimes GPS location. This tool shows it and can strip it all.")),
"wordcount": ("Word Counter counts words, characters, sentences, paragraphs and reading time as you type — built for essays, articles, captions and SEO limits.",
 ["Check an essay or assignment word limit",
  "Keep a meta description or caption within character limits",
  "Estimate reading time for a blog post"],
 ["Reading time assumes about 200 words per minute.",
  "Character count with and without spaces are both shown.",
  "Paste plain text for the most accurate sentence count."],
 ["Paste or type your text.",
  "Counts update instantly as you edit.",
  "Copy the result or keep writing."],
 ("How is reading time calculated?", "Total words divided by an average reading speed of about 200 words per minute.")),
"case": ("Case Converter transforms text between UPPERCASE, lowercase, Title Case, Sentence case, camelCase, snake_case and more in one click.",
 ["Fix text typed with Caps Lock on",
  "Make Title Case headings for articles and videos",
  "Convert variable names between camelCase and snake_case"],
 ["Title Case capitalises every main word — ideal for headings.",
  "camelCase and snake_case are for code identifiers.",
  "Your original text stays in the box until you copy the result."],
 ["Paste your text.",
  "Tap the case style you need.",
  "Copy the converted text."],
 ("What is the difference between camelCase and PascalCase?", "camelCase starts lowercase (myVariable); PascalCase starts uppercase (MyVariable). Both remove spaces between words.")),
"slug": ("Slug Generator turns any title into a clean, URL-friendly slug for blog posts, product pages and SEO-friendly links.",
 ["Create a blog post URL from its headline",
  "Make clean product page URLs for a shop",
  "Generate readable links for documentation pages"],
 ["Short slugs with main keywords rank and share better.",
  "Avoid stop words like 'the' and 'and' in long titles.",
  "Never change a slug after publishing without a redirect."],
 ["Type or paste your title.",
  "Copy the generated slug.",
  "Use it in your URL or permalink settings."],
 ("What makes a good URL slug?", "Lowercase words separated by hyphens, containing the main keyword, with no special characters or spaces.")),
"lines": ("Remove Duplicate Lines cleans lists by deleting repeated lines, sorting A–Z and trimming empty lines — for data cleanup in seconds.",
 ["Deduplicate an email or phone number list",
  "Sort a list of names alphabetically",
  "Clean copied data before pasting into Excel"],
 ["Duplicates are matched exactly — check trailing spaces first.",
  "Sort after deduplicating for a tidy final list.",
  "Keep a copy of the original list before bulk cleaning."],
 ["Paste your list, one item per line.",
  "Choose remove duplicates, sort, or trim blanks.",
  "Copy the cleaned list."],
 ("Does it remove near-duplicates with different spacing?", "Trim empty lines and spaces first with the trim option, then duplicates match exactly and are removed.")),
"findreplace": ("Find & Replace swaps every occurrence of a word or phrase in your text, with a case-sensitive option — bulk editing without a word processor.",
 ["Rename a product or company throughout a document",
  "Fix a repeated spelling mistake everywhere at once",
  "Replace placeholder text like [Name] in a template"],
 ["Use case-sensitive mode when 'Apple' and 'apple' must differ.",
  "Check the replacement count before copying the result.",
  "Keep a backup of long text before bulk replacement."],
 ["Paste your text.",
  "Enter the find and replace values.",
  "Copy the updated text."],
 ("Can I replace with an empty value?", "Yes — leave the replace box empty to delete every occurrence of the find text.")),
"lorem": ("Lorem Ipsum Generator creates placeholder paragraphs, sentences or words for designs, mockups and templates before real content is ready.",
 ["Fill a website mockup with realistic dummy text",
  "Test how a layout handles long paragraphs",
  "Placeholder content for brochure and app designs"],
 ["Generate by paragraphs for pages, by words for buttons and labels.",
  "Replace dummy text before publishing — search engines dislike it.",
  "Match the placeholder length to the expected real content."],
 ["Choose paragraphs, sentences or words.",
  "Set the amount and generate.",
  "Copy the placeholder text."],
 ("Why use Lorem Ipsum instead of real text?", "It shows layout, spacing and typography without distracting reviewers with actual wording.")),
"password": ("Password Generator creates strong random passwords on your device using cryptographic randomness, with custom length and character types.",
 ["Create a unique password for every account",
  "Generate a long passphrase-style password for banking",
  "Make temporary passwords for shared logins"],
 ["16+ characters with symbols is strong for most accounts.",
  "Never reuse a password across websites.",
  "Store passwords in a password manager, not in notes or chats."],
 ["Choose length and character types.",
  "Tap Generate New until you like one.",
  "Copy it straight into your password manager."],
 ("Are generated passwords sent anywhere?", "No. They are created with your browser's cryptographic random generator on your device and never leave it.")),
"uuid": ("UUID Generator creates random UUID v4 identifiers, one or hundreds at a time, for databases, APIs and test data.",
 ["Generate primary keys for database records",
  "Create unique IDs for API testing",
  "Bulk-generate identifiers for sample data"],
 ["UUID v4 is random — collision chance is practically zero.",
  "Generate up to 500 at once for test fixtures.",
  "UUIDs are not passwords; do not use them as secrets."],
 ["Choose how many UUIDs you need.",
  "Tap Generate.",
  "Copy one or all of them."],
 ("What is a UUID v4?", "A 128-bit random identifier written like 550e8400-e29b-41d4-a716-446655440000, designed to be unique without a central registry.")),
"qr": ("QR Code Generator makes scannable QR codes for links, text, phone numbers and Wi-Fi, downloadable as a PNG for print or sharing.",
 ["QR code for your shop's UPI or menu link",
  "Wi-Fi QR code for guests and customers",
  "Link a printed poster to a website or form"],
 ["Test the code with your phone camera before printing.",
  "Shorter links make simpler, easier-to-scan codes.",
  "Print at least 2×2 cm for reliable scanning."],
 ["Enter a link, text, phone or Wi-Fi detail.",
  "Pick size and color.",
  "Download the QR code PNG."],
 ("Do QR codes expire?", "No. A static QR code like this encodes the data directly and works forever, as long as the linked page exists.")),
"json": ("JSON Formatter beautifies, validates and minifies JSON with clear error messages — the everyday companion for API debugging.",
 ["Pretty-print an API response to read it",
  "Validate JSON config before deploying",
  "Minify JSON to reduce payload size"],
 ["The error message points near the first syntax problem.",
  "Formatted JSON is for humans; minified is for machines.",
  "Never paste API keys or secrets into any online tool."],
 ["Paste your JSON.",
  "Tap Format to beautify or Minify to compress.",
  "Copy the result."],
 ("Why does my JSON fail validation?", "Common causes: trailing commas, single quotes instead of double quotes, and unquoted keys. The error message shows where parsing stopped.")),
"base64": ("Base64 Encode / Decode converts text to Base64 and back, UTF-8 safe for Hindi and emoji, with a clear size guard for very large text.",
 ["Encode text for APIs and config files",
  "Decode a Base64 string from a log or token",
  "Check what a Base64 blob actually contains"],
 ["Base64 is encoding, not encryption — anyone can decode it.",
  "Encoded text grows by about one third.",
  "Very large text (over 2 million characters) should be split into parts."],
 ["Paste your text or Base64 string.",
  "Tap Encode or Decode.",
  "Copy the result."],
 ("Is Base64 secure?", "No. Base64 only re-encodes data for safe transport; it provides no secrecy. Use real encryption for sensitive data.")),
"urlcodec": ("URL Encode / Decode percent-encodes links and text so they survive in URLs, and decodes messy encoded links back to readable form.",
 ["Encode a search query or redirect parameter",
  "Decode a long encoded link to see where it goes",
  "Prepare text for a WhatsApp or share URL"],
 ["Spaces become %20; special characters get percent codes.",
  "Decode suspicious links before opening them.",
  "Encode only the parameter value, not the whole URL structure."],
 ["Paste a URL or text.",
  "Tap Encode or Decode.",
  "Copy the result."],
 ("What does %20 mean in a URL?", "It is the percent-encoding of a space character, used because URLs cannot contain literal spaces.")),
"hash": ("Hash Generator computes SHA-1, SHA-256, SHA-384 and SHA-512 hashes of any text instantly in your browser.",
 ["Verify a downloaded file's checksum text",
  "Compare two texts by their fingerprints",
  "Learn how hashing works for security studies"],
 ["Hashes are one-way — you cannot recover the original text.",
  "SHA-256 is the modern default; SHA-1 is legacy only.",
  "One changed character completely changes the hash."],
 ["Type or paste your text.",
  "Tap Generate Hashes.",
  "Copy the hash you need."],
 ("Can a hash be reversed?", "No. Hashing is one-way; the only way back is guessing the input and comparing hashes, which is infeasible for strong inputs.")),
"color": ("Color Converter translates colors between HEX, RGB and HSL with a visual picker, for CSS, design tools and documents.",
 ["Get the RGB value of a brand HEX color",
  "Pick a color visually and copy its HEX code",
  "Convert HSL design tokens to HEX for CSS"],
 ["HEX is standard for CSS; RGB suits print-ish workflows.",
  "HSL makes lighter/darker variants easy by changing lightness.",
  "Check contrast ratios for text accessibility."],
 ["Pick a color or enter a value.",
  "See HEX, RGB and HSL together.",
  "Copy the format you need."],
 ("What is the difference between RGB and HSL?", "RGB mixes red, green and blue light; HSL describes hue, saturation and lightness, which is easier for humans to adjust.")),
"unit": ("Unit Converter handles length, weight, temperature, data and speed conversions instantly — km to miles, kg to pounds, Celsius to Fahrenheit and more.",
 ["Convert km to miles for travel planning",
  "Kg to pounds for fitness and shipping",
  "MB/GB conversions for data plans and files"],
 ["Temperature conversion is not a simple ratio — the tool handles the offset.",
  "1 GB is 1000 MB in storage marketing, 1024 MiB in computing.",
  "Results update as you type; swap direction anytime."],
 ["Choose a category like length or weight.",
  "Enter a value and pick units.",
  "Read the instant conversion."],
 ("How many km are in a mile?", "One mile is exactly 1.609344 kilometres.")),
"percent": ("Percentage Calculator finds percent of a number, percentage increase and decrease, and the difference between two values.",
 ["Work out a discount amount while shopping",
  "Calculate marks percentage from total marks",
  "Measure price increase or salary hike percent"],
 ["Percentage increase uses the original value as the base.",
  "A 50% increase then 50% decrease does not return to the start.",
  "For GST-inclusive prices, use the GST Calculator instead."],
 ["Choose the calculation type.",
  "Enter your numbers.",
  "Read the result instantly."],
 ("How do I calculate percentage increase?", "Subtract the old value from the new, divide by the old value, and multiply by 100.")),
"gst": ("GST Calculator adds or removes GST with the CGST and SGST split, made for Indian billing, invoices and price checks.",
 ["Find GST on a product price before billing",
  "Extract the base price from a GST-inclusive amount",
  "Check CGST/SGST split for intra-state invoices"],
 ["Intra-state sales split GST into CGST + SGST; inter-state uses IGST.",
  "Removing GST divides by (1 + rate/100), not just subtracting percent.",
  "Match the rate slab (5, 12, 18, 28%) to your product category."],
 ["Enter the amount and GST rate.",
  "Choose Add GST or Remove GST.",
  "See tax, CGST, SGST and total."],
 ("How is GST removed from an inclusive price?", "Base price = inclusive price ÷ (1 + GST rate/100). For ₹11,800 at 18%, the base is ₹10,000 and GST is ₹1,800.")),
"emi": ("EMI Calculator shows monthly EMI, total interest and total payment for home, car and personal loans, so you can compare offers honestly.",
 ["Compare loan offers from different banks",
  "Plan a home or car loan budget",
  "See how tenure changes total interest"],
 ["Longer tenure lowers EMI but raises total interest a lot.",
  "Compare total interest, not just the monthly EMI.",
  "Even 0.5% rate difference matters over 20 years."],
 ["Enter loan amount, interest rate and tenure.",
  "Adjust values to compare scenarios.",
  "Read EMI, total interest and total payment."],
 ("What formula does the EMI calculator use?", "EMI = P × r × (1+r)^n ÷ ((1+r)^n − 1), where P is principal, r the monthly rate and n the number of months.")),
"bmi": ("BMI Calculator computes Body Mass Index from height and weight with its category, a quick health screening used worldwide.",
 ["Check whether weight is in the healthy range",
  "Track BMI while following a fitness plan",
  "Screening before a detailed health checkup"],
 ["BMI does not distinguish muscle from fat — athletes may read high.",
  "Healthy range for most adults is 18.5–24.9.",
  "BMI is a guide only; consult a doctor for health decisions."],
 ["Enter your height and weight.",
  "Read your BMI and category instantly.",
  "Use it as a starting point, not a diagnosis."],
 ("What is a healthy BMI range?", "For most adults, 18.5 to 24.9 is considered healthy; below is underweight, 25–29.9 overweight, and 30+ obese.")),
"age": ("Age Calculator finds exact age in years, months and days from a date of birth, plus total days lived and the next birthday countdown.",
 ["Check exact age for school or job eligibility",
  "Find age on a specific date for forms",
  "Count days until the next birthday"],
 ["Government forms often need age as on a specific date — enter it.",
  "Leap years are handled automatically.",
  "Total days lived is a fun number for milestones."],
 ["Enter date of birth.",
  "Optionally pick the 'age at' date.",
  "Read exact age and total days."],
 ("How is exact age calculated?", "By comparing year, month and day components between the birth date and the target date, borrowing days/months where needed.")),
"bgremove": ("Background Remover cuts out a person with an AI model (MediaPipe) or removes a solid-color background, giving a transparent PNG in seconds.",
 ["Make a transparent product or profile photo",
  "Remove the background for a passport-style picture",
  "Create stickers and thumbnails with clean cutouts"],
 ["Clear person photos with good light give the best AI cutout.",
  "Solid-color mode works best for logos and product shots on plain backgrounds.",
  "Download PNG to keep transparency; JPG would fill it white."],
 ["Choose your photo.",
  "Pick AI Person Cutout or Solid Color mode.",
  "Download the transparent PNG."],
 ("Is my photo uploaded for background removal?", "No. The AI model downloads to your browser once, then your photo is processed on your device.")),
"pdfmerge": ("Merge PDF combines two or more PDF files into one, in your chosen order — for applications, reports and scanned document sets.",
 ["Combine ID, certificates and forms into one application PDF",
  "Merge monthly invoices into a single file",
  "Join scanned chapters into one document"],
 ["Arrange files in the order pages should appear.",
  "Password-protected PDFs must be unlocked before merging.",
  "Compress the merged file afterwards if it is too large to send."],
 ["Add two or more PDF files.",
  "Reorder them if needed.",
  "Download the merged PDF."],
 ("Is there a limit on PDF size or pages?", "Files up to 200 MB each are accepted; practical speed depends on your device. Desktop browsers handle large merges fastest.")),
"pdfsplit": ("Split PDF extracts selected pages from a PDF into a new file — send only the pages that matter instead of a 200-page document.",
 ["Extract one chapter or form page from a big PDF",
  "Separate each invoice from a combined statement",
  "Pull signature pages for quick sharing"],
 ["Use ranges like 1-3, 5, 8 to pick exact pages.",
  "Check the page count first with PDF Info if unsure.",
  "Keep the original until the extracted file is verified."],
 ["Choose your PDF.",
  "Enter the pages or ranges to extract.",
  "Download the new PDF."],
 ("Can I split a PDF into single pages?", "Yes — extract pages one at a time, or use ranges to create smaller multi-page files.")),
"pdfrotate": ("Rotate PDF turns every page of a PDF by 90, 180 or 270 degrees — the fix for sideways or upside-down scans.",
 ["Fix a sideways scanned certificate",
  "Correct landscape pages in a portrait document",
  "Straighten a PDF before printing"],
 ["Rotation applies to all pages; split first if only some pages are wrong.",
  "270° is the same as 90° in the opposite direction.",
  "Text stays selectable after rotation."],
 ["Choose your PDF.",
  "Pick 90, 180 or 270 degrees.",
  "Download the rotated PDF."],
 ("Will rotating affect PDF quality?", "No. Page rotation only changes orientation metadata and content placement; nothing is re-rendered.")),
"text2pdf": ("Text to PDF turns typed or pasted text into a clean multi-page A4 PDF — notes, letters and documents without a word processor.",
 ["Turn notes into a shareable PDF",
  "Create a simple letter or application PDF",
  "Save copied text as a proper document"],
 ["Long text flows onto new A4 pages automatically.",
  "Add a title line at the top for a cleaner document.",
  "For designed invoices or resumes, use those dedicated tools."],
 ["Type or paste your text.",
  "Preview the layout.",
  "Download the A4 PDF."],
 ("Does Text to PDF support Hindi text?", "Basic Latin text renders best. For complex scripts, check the preview carefully before downloading.")),
"pdfinfo": ("PDF Info & Text Extractor shows page count, file size and metadata, and extracts the text layer so you can copy content from a PDF.",
 ["Check pages and size before uploading a PDF",
  "Copy text out of a report or ebook PDF",
  "Inspect who created a PDF and when"],
 ["Scanned PDFs have no text layer — use OCR for those.",
  "Metadata can reveal author and software used.",
  "Extracted text keeps reading order for most documents."],
 ["Choose your PDF.",
  "Read its info and extracted text.",
  "Copy the text you need."],
 ("Why is no text extracted from my PDF?", "It is likely a scanned image PDF without a text layer. Run its pages through OCR — Image to Text instead.")),
"pdfeditor": ("PDF Editor is a full in-browser workspace: edit existing text, add text, links, notes, stamps, shapes and form fields, run OCR, crop, extract and compress — files stay on your device.",
 ["Fix a typo or date inside an existing PDF",
  "Fill and sign a form PDF without printing",
  "Annotate a contract with highlights and sticky notes"],
 ["Use OCR mode for scanned PDFs so text becomes editable.",
  "Zoom in for precise placement of text and shapes.",
  "Download and reopen the file to verify before sending."],
 ["Open your PDF in the editor.",
  "Edit text, add annotations or form fields.",
  "Download the finished PDF."],
 ("Can I edit a scanned PDF?", "Yes — the built-in OCR converts scanned pages into editable text objects you can modify like a design editor.")),
"videocompress": ("Video Compressor shrinks a video by lowering resolution and bitrate right in the browser, downloading as WebM for easy sharing.",
 ["Shrink a large video for WhatsApp or email",
  "Reduce storage used by screen recordings",
  "Make a smaller clip for a website or form upload"],
 ["Processing runs in real time — keep the tab open and screen on.",
  "720p is a good balance for phone sharing.",
  "Shorter clips compress much faster than long videos."],
 ["Choose your video file.",
  "Pick resolution and bitrate.",
  "Let it process, then download the WebM."],
 ("Why is the output WebM and not MP4?", "Browsers can encode WebM natively without uploads. WebM plays in modern browsers and most players; convert later if a platform insists on MP4.")),
"videotrim": ("Video Trimmer cuts a start-to-end clip from any video in the browser — keep the best moment, drop the rest.",
 ["Cut the highlight from a long recording",
  "Trim intro/outro before posting a reel",
  "Extract a short clip for a status or story"],
 ["Set start and end precisely with the time fields.",
  "Trimming before compressing saves processing time.",
  "Output is WebM, playable in modern browsers and players."],
 ["Choose your video.",
  "Set start and end times.",
  "Download the trimmed clip."],
 ("Does trimming re-encode the video?", "Yes, the clip is rendered in your browser, which is why processing takes about as long as the clip itself.")),
"videothumb": ("Video Thumbnail Extractor grabs any frame from a video as a JPG or PNG — for YouTube thumbnails, posters and previews.",
 ["Pick the sharpest frame as a YouTube thumbnail",
  "Create a poster image for a video post",
  "Snapshot a moment from a recording"],
 ["Pause on a sharp, expressive frame before capturing.",
  "PNG is crisper for text; JPG is smaller for photos.",
  "Capture a few frames and choose the best."],
 ["Choose your video and seek to a frame.",
  "Capture the frame.",
  "Download it as JPG or PNG."],
 ("What resolution is the thumbnail?", "The same resolution as the video frame, so 1080p videos give full-HD thumbnails.")),
"summarize": ("Text Summarizer uses extractive analysis — scoring sentences by important words — to pick the key lines from long articles, essays and reports, instantly on your device.",
 ["Get the gist of a long article or news story",
  "Shorten notes before an exam or meeting",
  "Preview a document before reading it fully"],
 ["Works best on structured text with clear sentences.",
  "Choose fewer sentences for a tighter summary.",
  "It selects original sentences; it does not rewrite like an AI model."],
 ["Paste the long text.",
  "Choose summary length.",
  "Copy the key sentences."],
 ("Is this an AI summarizer?", "No AI model is used. It is smart extractive analysis: sentences containing the most important words are selected, all on your device.")),
"sentiment": ("Sentiment Analyzer scores text as positive, negative or neutral using a sentiment word list — a fast check of tone for reviews, captions and messages.",
 ["Check the tone of a customer review",
  "Test whether a caption sounds positive",
  "Scan feedback comments for mood"],
 ["Sarcasm and context can fool word-list analysis.",
  "Longer text gives a more reliable score.",
  "Use it as a tone indicator, not a judgement."],
 ["Paste your text.",
  "Tap Analyze.",
  "Read the score and highlighted words."],
 ("How does sentiment scoring work?", "Words with known positive or negative weight are counted and combined into a score; the balance decides the label.")),
"keywords": ("Keyword Extractor finds the most important keywords and phrases in any text by frequency analysis — useful for SEO titles, tags and topic checks.",
 ["Find SEO keywords in an article draft",
  "Generate tags for a blog post or video",
  "Check what a document is really about"],
 ["Remove your brand name from results when targeting generic keywords.",
  "Phrases of two-three words often match search queries better.",
  "Compare keywords across competitor articles for gaps."],
 ["Paste your text.",
  "Tap Extract.",
  "Copy the ranked keywords and phrases."],
 ("How are keywords ranked?", "By how often meaningful words and phrases appear, ignoring common stop words like 'the' and 'and'.")),
"grammar": ("Grammar & Writing Checker applies rule-based fixes for capitalization, spacing, repeated words and punctuation — a fast clean-up before sending.",
 ["Clean up an email before sending",
  "Fix spacing and capitalisation in an essay",
  "Catch repeated words like 'the the'"],
 ["It fixes mechanical mistakes, not style or facts.",
  "Always read the corrected text once yourself.",
  "Works instantly on your device; text is not uploaded."],
 ["Paste your text.",
  "Tap Check and review fixes.",
  "Copy the corrected text."],
 ("Does it check spelling like a dictionary?", "It focuses on capitalization, spacing, repeated words and punctuation rules rather than full dictionary spell-checking.")),
"imganalyze": ("Image Analyzer measures brightness, contrast, sharpness, dominant colors and overall quality of a photo, pixel by pixel on your device.",
 ["Check if a photo is too dark or washed out",
  "Judge sharpness before printing a picture",
  "Compare quality of two versions of an image"],
 ["Higher sharpness scores mean crisper edges.",
  "Very dark or bright averages suggest exposure problems.",
  "Analysis is measurement, not an AI opinion of the photo."],
 ["Choose your image.",
  "Read brightness, contrast and sharpness scores.",
  "Use the tips to improve the photo."],
 ("How is sharpness measured?", "By analysing edge strength between neighbouring pixels — sharper photos have stronger, cleaner edges.")),
"audiotrim": ("Audio Trimmer cuts a start-to-end clip from MP3, WAV, M4A or OGG audio and downloads it as WAV — ringtones and clips in seconds.",
 ["Make a ringtone from a favourite song part",
  "Trim silence from a voice recording",
  "Extract a short clip for a reel or status"],
 ["WAV output is lossless but larger than MP3.",
  "Trim tight start/end points for a clean ringtone loop.",
  "Convert afterwards if you need a smaller file."],
 ["Choose your audio file.",
  "Set start and end times.",
  "Download the trimmed WAV."],
 ("Which audio formats are supported?", "MP3, WAV, M4A and OGG inputs are supported in modern browsers; the trimmed clip downloads as WAV.")),
"audioconvert": ("Audio Converter & Compressor converts audio to WAV and shrinks it with mono, sample-rate and bit-depth options for smaller voice files.",
 ["Convert M4A recordings to universal WAV",
  "Shrink voice notes with mono + lower sample rate",
  "Prepare audio for editing software"],
 ["Mono halves size and is fine for voice.",
  "16 kHz sample rate is plenty for speech.",
  "Keep stereo and 44.1 kHz for music quality."],
 ["Choose your audio file.",
  "Pick mono/stereo, sample rate and bit depth.",
  "Download the converted WAV."],
 ("Why convert to WAV?", "WAV is uncompressed and plays everywhere, making it ideal for editing and archiving, though files are larger than MP3.")),
"voicerecorder": ("Voice Recorder captures your microphone in the browser and downloads the recording — voice notes, practice sessions and quick memos without an app.",
 ["Record a voice note or reminder",
  "Practice a speech or interview answer",
  "Capture a song idea or lecture snippet"],
 ["Allow microphone permission when the browser asks.",
  "Use headphones to avoid echo in quiet rooms.",
  "Recordings are created locally; nothing is uploaded."],
 ["Tap record and allow the microphone.",
  "Speak, then stop when done.",
  "Play back and download the recording."],
 ("Where is my recording stored?", "Only on your device. The audio file is created in your browser for download and is never uploaded.")),
"meme": ("Meme Maker adds bold top and bottom text to any image with classic meme styling, ready to download and share.",
 ["Make a funny meme from a photo",
  "Add captions to a reaction image",
  "Create shareable posts for social media"],
 ["Short, punchy text reads best at small sizes.",
  "White text with black outline stays readable on any photo.",
  "Square images share best on most platforms."],
 ["Choose your image.",
  "Type top and bottom text.",
  "Download your meme."],
 ("Can I use my own photo for a meme?", "Yes — any image from your device works, and it is processed in your browser, not uploaded.")),
"gifmaker": ("GIF Maker turns multiple images into an animated GIF with frame-speed control — slideshows, product spins and reaction GIFs.",
 ["Animate product photos into a spinning GIF",
  "Make a slideshow GIF from trip photos",
  "Create a looping reaction GIF from frames"],
 ["Same-size frames give the smoothest animation.",
  "Fewer frames and smaller width keep the GIF file light.",
  "Around 10 fps looks good for most GIFs."],
 ["Add your images in order.",
  "Set frame speed and size.",
  "Download the animated GIF."],
 ("How many frames can a GIF have?", "Dozens of frames work well; very large GIFs get heavy, so keep width moderate for sharing.")),
"invoice": ("Invoice Generator creates a professional invoice with items, quantities, GST, totals and PDF download — billing for shops, freelancers and services.",
 ["Bill a customer with GST breakup",
  "Create a freelance service invoice in a minute",
  "Generate a receipt-style PDF for records"],
 ["Double-check GSTIN, amounts and totals before sending.",
  "Add your UPI ID or bank details in the notes for faster payment.",
  "Save the PDF with the invoice number as filename."],
 ["Fill seller, buyer and item details.",
  "Check GST and totals in the preview.",
  "Download the invoice PDF."],
 ("Does the invoice support GST?", "Yes — CGST/SGST or IGST style tax lines with percentage rates and a clear total, ready for Indian billing.")),
"resume": ("Resume Builder combines professional templates with smart on-device writing helpers — summary writer, skill suggestions, bullet improver and job-keyword match — and exports a designed PDF.",
 ["Build an ATS-friendly resume for a job application",
  "Improve experience bullets with stronger verbs",
  "Match your resume keywords to a job description"],
 ["Tailor keywords to each job description you apply for.",
  "Add true numbers to bullets — sales, guests, rooms, time saved.",
  "Review every generated line; never claim experience you do not have."],
 ["Fill your details or load the sample.",
  "Use Smart Improve and pick a template.",
  "Download the resume PDF."],
 ("Is the resume written by AI?", "The helpers are smart rule-based writing tools on your device, not an AI model. They improve only the details you provide and never invent jobs.")),
"signature": ("Signature Maker lets you draw or type your signature and download it as a transparent PNG for documents, forms and PDFs.",
 ["Sign a PDF or form without printing",
  "Create a transparent signature for invoices",
  "Make a neat typed signature in a handwriting style"],
 ["Draw slowly for a smoother signature line.",
  "Transparent PNG sits cleanly on any document background.",
  "Keep your signature file private like a password."],
 ["Draw with mouse/finger or type your name.",
  "Adjust thickness and color.",
  "Download the transparent PNG."],
 ("Is a PNG signature legally valid?", "It is accepted for many everyday documents, but legal validity depends on the document and jurisdiction — check requirements for important contracts.")),
"barcode": ("Barcode Generator creates Code 128, EAN-13, Code 39 and UPC barcodes as PNG or SVG for products, labels and inventory.",
 ["Label products for a shop or warehouse",
  "Generate EAN-13 codes for retail packaging",
  "Make asset tags for equipment"],
 ["EAN-13 and UPC need exact digit counts with a check digit.",
  "SVG scales perfectly for print; PNG suits documents.",
  "Test-scan the printed barcode before mass printing."],
 ["Enter the code value and pick a format.",
  "Preview the barcode.",
  "Download PNG or SVG."],
 ("Which barcode format should I use?", "EAN-13 for retail products, UPC for North America, Code 128 for general labels and inventory, Code 39 for simple alphanumeric tags.")),
"ocr": ("OCR — Image to Text extracts English or Hindi text from photos, screenshots and scanned pages using the Tesseract OCR engine in your browser.",
 ["Copy text from a screenshot or photo",
  "Digitise a printed page or notice",
  "Extract Hindi text from a document image"],
 ["Straight, well-lit, high-contrast images OCR best.",
  "Choose Hindi language for Devanagari text.",
  "Always proofread — OCR can confuse similar characters."],
 ["Choose your image.",
  "Pick English or Hindi and extract.",
  "Copy or download the text."],
 ("Is my image uploaded for OCR?", "No. The OCR engine downloads once from a CDN, then your image is processed in your browser.")),
"speech2text": ("Speech to Text turns your voice into typed text using your browser's speech recognition, in English, Hindi and Urdu.",
 ["Dictate notes instead of typing",
  "Transcribe a spoken draft or idea",
  "Type Hindi by speaking it"],
 ["Chrome gives the best recognition quality.",
  "Speak in short, clear sentences near the microphone.",
  "Privacy: Chrome may process audio with its online speech service."],
 ["Pick your language.",
  "Tap Start Listening and speak.",
  "Copy or download the transcript."],
 ("Is Speech to Text fully offline?", "Not always. Depending on the browser — Chrome in particular — audio may be sent to the browser's online speech service. This is stated on the tool.")),
"backlink": ("Backlink Generator prepares quality directory listings, ready-to-paste descriptions, anchor text, snippets and outreach emails for your website — you submit manually, one by one.",
 ["List a new website in quality startup/software directories",
  "Prepare consistent business descriptions for listings",
  "Draft guest-post and outreach emails"],
 ["Submit only to relevant, quality directories — by hand.",
  "Never mass-submit or auto-submit; spammy links can penalise a site.",
  "No ranking or backlink is guaranteed by any directory listing."],
 ["Enter your website and tap Auto Fill.",
  "Review the generated listings and snippets.",
  "Submit manually to directories that fit your site."],
 ("Does this tool create backlinks automatically?", "No. It prepares listings and links for manual submission. Automated or spammy link building violates search-engine guidelines and can harm a website.")),
"pdf2word": ("PDF to Word converts a PDF into an editable Word (.docx) document with headings and paragraphs, for documents that have a real text layer.",
 ["Edit a report that only exists as PDF",
  "Reuse content from an old PDF in a new document",
  "Convert a form or letter PDF for updating"],
 ["Works on text-based PDFs; scanned PDFs need OCR first.",
  "Complex tables and layouts may need cleanup in Word.",
  "Check headings and spacing after conversion."],
 ["Choose your PDF.",
  "Convert and preview the structure.",
  "Download the .docx file."],
 ("Why did my scanned PDF convert poorly?", "Scans are images without a text layer. Run OCR first, or use the PDF Editor's OCR mode to make text editable.")),
"word2pdf": ("Word to PDF converts a Word (.docx) or text file into a clean PDF document for sharing, printing and submissions.",
 ["Send a resume or letter as PDF",
  "Freeze a document layout for printing",
  "Submit assignments in PDF format"],
 ["PDF keeps layout identical on every device.",
  "Check page breaks after conversion.",
  "Fonts may substitute if the original font is unavailable."],
 ["Choose your .docx or .txt file.",
  "Convert in your browser.",
  "Download the PDF."],
 ("Are my documents uploaded for conversion?", "No. Conversion happens in your browser; the file stays on your device.")),
"pdfcompress": ("PDF Compressor reduces PDF file size with Light, Balanced or Strong compression — for email attachments and upload limits.",
 ["Shrink a PDF under a 2 MB upload limit",
  "Make scanned documents emailable",
  "Reduce storage of large report PDFs"],
 ["Balanced mode suits most documents.",
  "Strong mode may soften scanned images — check readability.",
  "Text-based PDFs compress less than scanned ones."],
 ["Choose your PDF.",
  "Pick Light, Balanced or Strong.",
  "Download the smaller PDF."],
 ("Will compression blur my PDF?", "Light and Balanced keep text crisp. Strong trades some image quality for size — preview before sending important documents.")),
"jpg2png": ("JPG to PNG converts JPG/JPEG images to PNG format instantly at full quality, for editing, transparency workflows and design tools.",
 ["Convert a photo to PNG for design editing",
  "Prepare images for tools that require PNG",
  "Avoid further JPG quality loss while editing"],
 ["PNG files are larger than JPG for photos.",
  "Conversion cannot restore detail JPG already discarded.",
  "Use PNG when you will edit and re-save repeatedly."],
 ["Choose your JPG image.",
  "Convert instantly.",
  "Download the PNG."],
 ("Does JPG to PNG improve quality?", "No — it preserves current quality losslessly from now on, but cannot recover detail the JPG already removed.")),
"png2jpg": ("PNG to JPG converts PNG images to JPG with quality control and a white background, for much smaller photo files.",
 ["Shrink PNG screenshots for sharing",
  "Convert images for forms that accept only JPG",
  "Reduce website image weight"],
 ["Transparent areas become white in JPG.",
  "Quality 85 is a good size/clarity balance.",
  "Keep PNG for logos and text-heavy graphics."],
 ["Choose your PNG image.",
  "Set JPG quality.",
  "Download the JPG."],
 ("What happens to transparency in PNG to JPG?", "JPG has no transparency, so transparent areas are filled with white.")),
"enhance": ("Photo Enhancer auto-improves brightness, contrast, color and sharpness with one-tap presets and 2x upscale, processed on your device.",
 ["Fix a dull or dark photo before posting",
  "Sharpen a slightly soft picture",
  "Upscale a small image 2x for sharing"],
 ["Presets are a starting point — compare before/after.",
  "Upscaling enlarges; it cannot invent true detail.",
  "Enhance before compressing for the best final file."],
 ["Choose your photo.",
  "Tap a preset or adjust sliders.",
  "Download the enhanced photo."],
 ("Is Photo Enhancer powered by AI?", "No AI model is used. It applies smart image-processing filters and upscale on your device, which is fast and private.")),
"whatsappdp": ("WhatsApp DP & Status Maker creates a perfect square 1080×1080 DP or full-screen 1080×1920 Status image with caption, without awkward cropping.",
 ["Make a DP that WhatsApp will not crop badly",
  "Design a full-screen status with a caption",
  "Frame a photo with background fill instead of cutting it"],
 ["Keep faces away from edges; WhatsApp shows DP in a circle.",
  "1080×1920 fills modern phone screens for status.",
  "Add a short caption for festivals, offers or quotes."],
 ["Choose your photo.",
  "Pick DP or Status size and add a caption.",
  "Download and set it in WhatsApp."],
 ("What size is a WhatsApp DP?", "WhatsApp displays DP as a circle from a square image; 1080×1080 px gives a sharp result on all phones.")),
"videotogif": ("Video to GIF converts a video clip to an animated GIF with start time, length, width and fps control — for reactions, demos and social posts.",
 ["Turn a funny moment into a shareable GIF",
  "Make a product demo GIF for a website",
  "Create a looping clip for chats and posts"],
 ["Shorter clips and smaller width keep GIF size manageable.",
  "10–15 fps is smooth enough for most GIFs.",
  "GIFs have no sound — add captions in the video if needed."],
 ["Choose your video.",
  "Set start, length, width and fps.",
  "Download the animated GIF."],
 ("Why is my GIF file large?", "GIF stores every frame as an image. Reduce width, fps or clip length to shrink it dramatically.")),
"mp4tomp3": ("MP4 to MP3 extracts audio from MP4 or any video and downloads it as MP3 up to 320 kbps — songs, lectures and voice from video files.",
 ["Extract a song from a music video",
  "Save lecture audio for listening on the go",
  "Get voice audio from a recorded meeting video"],
 ["320 kbps is near-transparent quality; 128 kbps halves size.",
  "Long videos take a little time to process in-browser.",
  "Only extract audio from content you have rights to use."],
 ["Choose your MP4 or video file.",
  "Pick MP3 quality up to 320 kbps.",
  "Download the MP3."],
 ("Is my video uploaded for MP4 to MP3?", "No. Audio extraction and MP3 encoding happen in your browser; the video never leaves your device.")),
}

# Accurate privacy notes where a tool is not 100% offline.
PRIVACY_NOTES = {
 "aichat": "The instant assistant works fully on your device. If you choose Load AI Model, a small AI model downloads once from a CDN and then chats run on your device; your messages are not uploaded.",
 "speech2text": "Speech recognition uses your browser's speech service, which in Chrome may process audio online. Your transcript stays in the page.",
 "ocr": "The OCR engine downloads once from a CDN; your image itself is processed in your browser and is not uploaded.",
 "bgremove": "The AI cutout model loads from a CDN; your photo is processed in your browser and is not uploaded.",
 "voicerecorder": "Recording happens on your device after you allow microphone access; the audio file is created locally for download.",
 "backlink": "No file is uploaded, but the website URL you enter is sent to our server so it can fetch that site's public title and description for Auto Fill. Listings are generated in your browser and you submit them manually — nothing is auto-submitted.",
 "pdfeditor": "Your PDF is processed in your browser and is not uploaded. The PDF/OCR libraries download once from a CDN.",
 "mp4tomp3": "Your video is processed in your browser and is not uploaded. The MP3 encoder library downloads once from a CDN.",
}
POPULAR = ["aichat", "compress", "bgremove", "pdfmerge", "resume", "invoice",
           "ocr", "qr", "videocompress", "password", "gst", "meme"]

def esc(s): return html.escape(str(s), quote=True)
def now_ist(): return datetime.datetime.now(IST)
def slugify(name): return re.sub(r'[^a-z0-9]+', '-', name.lower().replace('&', ' and ')).strip('-')

def load_json(path, default):
    try: return json.loads(pathlib.Path(path).read_text())
    except Exception: return default

def save_json(path, obj):
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1)); os.chmod(tmp, 0o600); tmp.replace(path)

def get_config():
    cfg = dict(DEFAULT_CFG); cfg.update(load_json(DATA / "seo-config.json", {})); return cfg

def save_config(cfg):
    clean = dict(DEFAULT_CFG)
    for k in ("auto", "autofix", "indexnow"): clean[k] = bool(cfg.get(k))
    for k in ("google_verification", "bing_verification"):
        v = str(cfg.get(k, "")).strip()
        m = re.search(r'content=["\']([A-Za-z0-9_\-]{10,120})["\']', v)
        if m: v = m.group(1)
        clean[k] = v if re.fullmatch(r'[A-Za-z0-9_\-]{10,120}', v) else ""
    save_json(DATA / "seo-config.json", clean)
    publish_verification(clean)
    return clean

def write_web(rel, content):
    """Write under WEB via tmp+replace; return True if content changed."""
    dest = WEB / rel
    try:
        if dest.read_text() == content: return False
    except Exception: pass
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".seo-tmp")
    tmp.write_text(content); os.chmod(tmp, 0o644); tmp.replace(dest)
    return True

def publish_verification(cfg=None):
    cfg = cfg or get_config()
    lines = []
    if cfg.get("google_verification"):
        lines.append(f'<meta name="google-site-verification" content="{esc(cfg["google_verification"])}">')
    if cfg.get("bing_verification"):
        lines.append(f'<meta name="msvalidate.01" content="{esc(cfg["bing_verification"])}">')
    return write_web("seo-head.html", ("\n".join(lines) + "\n") if lines else "")

# Renamed tools keep their original URL slug (SEO + shared links).
SLUG_OVERRIDES = {"summarize": "ai-text-summarizer", "sentiment": "ai-sentiment-analyzer",
                  "keywords": "ai-keyword-extractor", "imganalyze": "ai-image-analyzer",
                  "resume": "ai-resume-builder", "enhance": "ai-photo-enhancer"}

def parse_tools(app_js):
    cats = dict(re.findall(r'(\w+):"([^"]+)"', re.search(r'const CATS=\{([^}]+)\}', app_js).group(1)))
    tools = []
    for m in re.finditer(r'\{id:"([^"]+)",cat:"([^"]+)",icon:"([^"]*)",name:"([^"]+)",desc:"([^"]+)",kw:"([^"]*)"\}', app_js):
        tid, cat, icon, name, desc, kw = m.groups()
        tools.append(dict(id=tid, cat=cat, icon=icon, name=name, desc=desc, kw=kw,
                          slug=SLUG_OVERRIDES.get(tid, slugify(name))))
    return cats, tools

def trim_desc(text, limit=158):
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= limit: return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:—-')
    return cut + "…"

# Share row shipped pre-filled in every generated page (home + tools);
# app.js re-renders the same row on SPA navigation. Keep the two in sync.
_SHARE_ICONS = {
 "native": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
 "wa": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.5 8.5 0 0 1-12.4 7.5L3 21l2-5.4A8.5 8.5 0 1 1 21 11.5z"/></svg>',
 "tg": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 2 11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>',
 "x": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M4 4l16 16M20 4L4 20"/></svg>',
 "fb": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>',
 "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
}

def share_row_html(title, url):
    """Share buttons for the canonical 1qtools.com URL, title = tool name."""
    q = lambda s: urllib.parse.quote(s, safe="")
    t, u, tu = q(title), q(url), q(title + " " + url)
    i = _SHARE_ICONS
    return (
        '<span class="share-label">Share</span>'
        f'<button type="button" class="share-btn share-native" data-share-native aria-label="Share">{i["native"]}<span>Share</span></button>'
        f'<a class="share-btn share-wa" href="https://wa.me/?text={tu}" target="_blank" rel="noopener" aria-label="Share on WhatsApp">{i["wa"]}<span>WhatsApp</span></a>'
        f'<a class="share-btn share-tg" href="https://t.me/share/url?url={u}&amp;text={t}" target="_blank" rel="noopener" aria-label="Share on Telegram">{i["tg"]}<span>Telegram</span></a>'
        f'<a class="share-btn share-x" href="https://x.com/intent/post?text={t}&amp;url={u}" target="_blank" rel="noopener" aria-label="Share on X">{i["x"]}<span>X</span></a>'
        f'<a class="share-btn share-fb" href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="noopener" aria-label="Share on Facebook">{i["fb"]}<span>Facebook</span></a>'
        f'<button type="button" class="share-btn share-copy" data-share-copy aria-label="Copy link">{i["copy"]}<span>Copy Link</span></button>'
    )

def asset_hash(rel):
    try: return hashlib.sha256((WEB / rel).read_bytes()).hexdigest()[:8]
    except Exception: return "1"

class Generator:
    def __init__(self, template, cats, tools, lastmod):
        self.template, self.cats, self.tools, self.lastmod = template, cats, tools, lastmod
        self.css_v, self.js_v = asset_hash("style.css"), asset_hash("app.js")
        self.qr_v = asset_hash("vendor/qrcode.min.js")

    def head_meta(self, title, desc, canonical, graph, keywords="", og_image=None):
        return f'''<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{f'<meta name="keywords" content="{esc(keywords)}">' if keywords else ''}
<meta name="author" content="1QUANT">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="en" href="{canonical}">
<link rel="alternate" hreflang="x-default" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">
<meta name="theme-color" content="#070b1d">
<meta property="og:type" content="website">
<meta property="og:site_name" content="1QTools">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image or (BASE + '/og.jpg')}">
<meta property="og:image:alt" content="1QTools by 1QUANT — free online tools">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{og_image or (BASE + '/og.jpg')}">
<link rel="manifest" href="/tools/manifest.webmanifest">
<link rel="dns-prefetch" href="https://cdn.jsdelivr.net">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph})}</script>
<!--# include virtual="/tools/seo-head.html" -->
<!--# include virtual="/tools/adsense-head.html" -->'''

    def page(self, title, desc, canonical, graph, seo_html="", tool=None, keywords="", static=False, share_title=None, og_image=None):
        p = self.template
        p = re.sub(r'<title>.*?</title>\n<meta name="description"[^>]*>',
                   lambda m: self.head_meta(title, desc, canonical, graph, keywords, og_image), p, flags=re.S)
        p = re.sub(r'(<strong id="tool-count">)\d+(</strong>)',
                   rf'\g<1>{len(self.tools)}\g<2>', p)
        p = re.sub(r'/tools/style\.css\?v=[^"]+', f'/tools/style.css?v={self.css_v}', p)
        p = re.sub(r'/tools/app\.js\?v=[^"]+', f'/tools/app.js?v={self.js_v}', p)
        p = re.sub(r'/tools/vendor/qrcode\.min\.js\?v=[^"]+', f'/tools/vendor/qrcode.min.js?v={self.qr_v}', p)
        if tool:
            # Exactly one H1 per page: demote the hidden home hero heading.
            p = p.replace('<h1>1QTools Free Online Tools,', '<div class="hero-h1">1QTools Free Online Tools,')
            p = p.replace('<span class="grad">Fast &amp; Private</span></h1>',
                          '<span class="grad">Fast &amp; Private</span></div>')
            p = p.replace('<section id="home-view">', '<section id="home-view" hidden>')
            p = p.replace('<section id="tool-view" hidden>', '<section id="tool-view">')
            p = p.replace('<span class="tool-icon big" id="tool-icon"></span>',
                          f'<span class="tool-icon big" id="tool-icon">{tool["icon"]}</span>')
            p = p.replace('<h1 id="tool-title"></h1>', f'<h1 id="tool-title">{esc(tool["name"])}</h1>')
            p = p.replace('<p id="tool-desc"></p>', f'<p id="tool-desc">{esc(tool["desc"])}</p>')
        if static:
            # About/Privacy/Terms are real pages: do not show the tools home
            # above their content, and keep exactly one H1 (the page title).
            p = p.replace('<h1>1QTools Free Online Tools,', '<div class="hero-h1">1QTools Free Online Tools,')
            p = p.replace('<span class="grad">Fast &amp; Private</span></h1>',
                          '<span class="grad">Fast &amp; Private</span></div>')
            p = p.replace('<section id="home-view">', '<section id="home-view" hidden>')
        if not tool:
            # Exactly one H1 per page: demote the hidden tool heading.
            p = p.replace('<h1 id="tool-title"></h1>', '<div id="tool-title"></div>')
        if seo_html:
            p = p.replace('</main>', seo_html + '\n</main>')
        # Share row: fill the template placeholders (home + tool views)
        # with this page's canonical URL so daily regeneration keeps the
        # buttons; inject them if an older template has no placeholder.
        share_inner = share_row_html(share_title or title, canonical)
        if 'data-share-row' in p:
            p = re.sub(r'(<div class="share-row[^"]*" data-share-row[^>]*>).*?(</div>)',
                       lambda m: m.group(1) + share_inner + m.group(2), p, flags=re.S)
        else:
            home_row = ('<div class="share-row" data-share-row aria-label="Share 1QTools">'
                        + share_inner + '</div>\n    ')
            tool_row = ('<div class="share-row share-row-tool" data-share-row aria-label="Share this tool">'
                        + share_inner + '</div>\n    ')
            p = p.replace('<div class="ad-slot"><!--# include virtual="/tools/ads-slot-home-top.html" --></div>',
                          home_row + '<div class="ad-slot"><!--# include virtual="/tools/ads-slot-home-top.html" --></div>', 1)
            p = p.replace('<div class="ad-slot"><!--# include virtual="/tools/ads-slot-tool-top.html" --></div>',
                          tool_row + '<div class="ad-slot"><!--# include virtual="/tools/ads-slot-tool-top.html" --></div>', 1)
        return p

    def org(self):
        return {"@type": "Organization", "@id": ORG + "/#org", "name": "1QUANT",
                "url": ORG + "/", "logo": ORG + "/favicon.png",
                "founder": {"@type": "Person", "name": "Abubakar"},
                "brand": {"@type": "Brand", "name": "1QTools", "url": BASE + "/"},
                "sameAs": ["https://www.instagram.com/1quant.dev/"]}

    def website(self):
        return {"@type": "WebSite", "@id": BASE + "/#website",
                "name": "1QTools", "alternateName": ["1Q Tools", "QTools", "1qtools.com", "QuantTools"],
                "url": BASE + "/", "description": "1QTools is a free online tools website by 1QUANT.",
                "inLanguage": "en", "publisher": {"@id": ORG + "/#org"},
                "potentialAction": {"@type": "SearchAction",
                    "target": {"@type": "EntryPoint", "urlTemplate": BASE + "/?q={search_term_string}"},
                    "query-input": "required name=search_term_string"}}

    def crumbs_ld(self, items):
        return {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
            for i, (n, u) in enumerate(items)]}

    def crumbs_html(self, items):
        parts = []
        for i, (n, u) in enumerate(items):
            parts.append(f'<a href="{u}">{esc(n)}</a>' if i < len(items) - 1 else f'<span aria-current="page">{esc(n)}</span>')
        return '<nav class="breadcrumbs" aria-label="Breadcrumb">' + ' <span aria-hidden="true">›</span> '.join(parts) + '</nav>'

    def related(self, t, n=6):
        kw = set(t['kw'].split())
        def score(x):
            return len(kw & set(x['kw'].split())) * 3 + (4 if x['cat'] == t['cat'] else 0) \
                   + (1 if x['id'] in POPULAR else 0)
        return sorted([x for x in self.tools if x['id'] != t['id']],
                      key=lambda x: (-score(x), x['name']))[:n]

    def faq(self, t):
        privacy = PRIVACY_NOTES.get(t['id'],
            f"No. The {t['name']} runs in your browser, so your files and text stay on your device and are not uploaded to a server.")
        qa = []
        content = TOOL_CONTENT.get(t['id'])
        if content:
            qa.append(content[4])
        qa += [
            (f"Is the {t['name']} free to use?",
             f"Yes. The {t['name']} on 1QTools is completely free, with no sign-up, no watermark and no usage limits."),
            (f"Are my files uploaded when I use the {t['name']}?", privacy),
            (f"Does the {t['name']} work on mobile?",
             f"Yes. The {t['name']} works on Android and iPhone browsers as well as tablets and desktop computers — nothing to install."),
        ]
        return qa

    def tool_page(self, t):
        cat_label = self.cats[t['cat']]; meta = CAT_META[t['cat']]
        url = f"{BASE}/tools/{t['slug']}/"
        title = f"{t['name']} Online Free — 1QTools"
        if len(title) > 62: title = f"{t['name']} Online Free"
        local_note = ("works on phone and desktop, files stay on your device."
                      if t['id'] not in ("speech2text", "backlink")
                      else "works on phone and desktop, no sign-up.")
        full = (f"{t['desc']} Free {t['name'].lower()} online — no sign-up, "
                f"{local_note}")
        if len(full) <= 158:
            desc = full
        else:
            first = t['desc'].split(' — ')[0].split('. ')[0].rstrip('.')
            desc = trim_desc(f"Free {t['name']} online: {(first[0].lower() + first[1:]) if first and (len(first) < 2 or first[1].islower()) else first}. "
                             "No sign-up, works on phone and desktop.")
        qa = self.faq(t)
        rel = self.related(t)
        kw_phrases = [w for w in t['kw'].split() if len(w) > 2][:8]
        graph = [self.org(), self.website(),
            {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title,
             "description": desc, "inLanguage": "en", "dateModified": self.lastmod,
             "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "SoftwareApplication", "name": t['name'],
             "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any (web browser)",
             "url": url, "description": t['desc'], "inLanguage": "en",
             "featureList": ", ".join(kw_phrases),
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
             "publisher": {"@id": ORG + "/#org"}},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]},
            {"@type": "HowTo", "name": f"How to use the {t['name']}",
             "step": [{"@type": "HowToStep", "position": i + 1, "text": s}
                      for i, s in enumerate(TOOL_CONTENT.get(t['id'], (None, None, None, meta['steps'], None))[3])]},
            self.crumbs_ld([("1QTools", BASE + "/"),
                            (cat_label, f"{BASE}/tools/category/{t['cat']}/"),
                            (t['name'], url)])]
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
        rel_html = "".join(
            f'<li><a href="/tools/{x["slug"]}/">{x["icon"]} {esc(x["name"])}</a> — {esc(x["desc"])}</li>'
            for x in rel)
        content = TOOL_CONTENT.get(t['id'])
        if content:
            about, c_uses, c_tips, c_steps, _ = content
        else:
            about, c_uses, c_tips, c_steps = meta['intro'], meta['uses'], meta['tips'], meta['steps']
        uses = "".join(f"<li>{esc(u)}</li>" for u in c_uses)
        tips = "".join(f"<li>{esc(u)}</li>" for u in c_tips)
        steps = "".join(f"<li>{esc(s)}</li>" for s in c_steps)
        seo = f'''<section class="seo-content">
{self.crumbs_html([("1QTools", "/"), (cat_label, f"/tools/category/{t['cat']}/"), (t['name'], url)])}
<h2>{esc(t['name'])} online — free, private, no sign-up</h2>
<p>{esc(about)}</p>
<p>This free online {esc(t['name'].lower())} by 1QTools (1QUANT) works directly in your browser on phone and desktop — no installation, no account and no watermark. People use it for {esc(', '.join(kw_phrases[:5]))} and similar everyday tasks.</p>
<h2>How to use the {esc(t['name'])}</h2><ol>{steps}</ol>
<h2>What you can do with it</h2><ul>{uses}</ul>
<h2>Tips for the best result</h2><ul>{tips}</ul>
<h2>Why use the {esc(t['name'])} on 1QTools?</h2>
<p>{esc(PRIVACY_NOTES.get(t['id'], f"The {t['name']} processes everything locally in your browser, so your files are not uploaded."))} The {esc(t['name'])} is free with no sign-up, no watermark and no usage limits, alongside {len(self.tools) - 1} other free 1QTools — explore more {esc(cat_label.lower())} below.</p>
<h2>Frequently asked questions</h2>{faq_html}
<h2>Related free tools</h2><ul>{rel_html}</ul>
<p>Browse all <a href="/">free online tools</a> or explore <a href="/tools/category/{t['cat']}/">{esc(cat_label)}</a>.</p>
</section>'''
        keywords = f"{t['name'].lower()} online free, {t['name'].lower()}, {t['kw']}, free online tools"
        return url, self.page(title, desc, url, graph, seo, tool=t, keywords=keywords, share_title=t['name'], og_image=f"{BASE}/og-{t['cat']}.jpg")

    def home_page(self):
        url = BASE + "/"
        title = f"1QTools — {len(self.tools)} Free Online Tools by 1QUANT"
        desc = trim_desc(f"1QTools (1qtools.com) offers {len(self.tools)} free online tools: AI chat, image compressor, background remover, "
                         "PDF, video and audio tools, invoice and resume builder, OCR and more. "
                         "No sign-up; most tools run fully in your browser.")
        qa = [("What is 1QTools?",
               "1QTools is the official name of 1qtools.com, a free online tools website by 1QUANT. It is also searched as 1Q Tools or QTools."),
              ("Are 1QTools really free?",
               f"Yes. All {len(self.tools)} tools are free with no sign-up, no watermark and no usage limits."),
              ("Are my files uploaded to a server?",
               "For most tools, no — they run in your browser and files stay on your device. Exceptions are stated on the tool: speech recognition may use your browser's online speech service, the Backlink Generator sends the website URL you enter to our server to fetch its public details, and some tools download libraries or AI models from a CDN. We also count visits anonymously and collect anonymous error reports; see the Privacy Policy."),
              ("Does 1QTools work on mobile?",
               "Yes. 1QTools is designed for phones first and also works on tablets and desktop browsers."),
              ("Who made 1QTools?",
               "1QTools is made by 1QUANT, a software company founded by Abubakar.")]
        graph = [self.org(), self.website(),
            {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title,
             "description": desc, "inLanguage": "en", "dateModified": self.lastmod},
            {"@type": "ItemList", "name": "1QTools — Free Online Tools",
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t['name'],
                                  "url": f"{BASE}/tools/{t['slug']}/"} for i, t in enumerate(self.tools)]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}]
        # Homepage already lists every tool above (app UI) — no duplicate
        # "All N free online tools" listing here (owner order 2026-12-24).
        # Keep only compact category internal links + FAQ for SEO.
        cat_links = " · ".join(
            f'<a href="/tools/category/{cat}/">{esc(label)}</a>'
            for cat, label in self.cats.items())
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
        seo = f'''<section class="seo-content">
<p>Browse by category: {cat_links}</p>
<h2>Frequently asked questions</h2>{faq_html}
</section>'''
        return url, self.page(title, desc, url, graph, seo,
                              keywords="1qtools, 1q tools, qtools, 1qtools.com, free online tools, ai chat, image compressor, background remover, pdf tools, resume builder, invoice generator, ocr",
                              share_title=f"1QTools — {len(self.tools)} Free Online Tools")

    def category_page(self, cat):
        label = self.cats[cat]; meta = CAT_META[cat]
        items = [t for t in self.tools if t['cat'] == cat]
        url = f"{BASE}/tools/category/{cat}/"
        title = f"{label} Online Free — 1QTools"
        desc = trim_desc(f"Free online {label.lower()}: " + ", ".join(t['name'] for t in items[:5]) +
                         ". No sign-up; most tools run fully in your browser.")
        qa = [(f"Are these {label.lower()} free?",
               f"Yes. All {len(items)} {label.lower()} on 1QTools are free with no sign-up or watermark."),
              ("Are my files uploaded?",
               "Most of these tools run in your browser and your files stay on your device. Any exception — such as speech recognition using your browser's online service, or the Backlink Generator fetching a website URL via our server — is stated clearly on that tool."),
              (f"Do {label.lower()} work on mobile?",
               "Yes, on Android and iPhone browsers as well as desktop.")]
        graph = [self.org(), self.website(),
            {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": title,
             "description": desc, "inLanguage": "en", "dateModified": self.lastmod},
            {"@type": "ItemList", "name": label,
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t['name'],
                                  "url": f"{BASE}/tools/{t['slug']}/"} for i, t in enumerate(items)]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]},
            self.crumbs_ld([("1QTools", BASE + "/"), (label, url)])]
        links = "".join(f'<li><a href="/tools/{t["slug"]}/">{t["icon"]} {esc(t["name"])}</a> — {esc(t["desc"])}</li>'
                        for t in items)
        uses = "".join(f"<li>{esc(u)}</li>" for u in meta['uses'])
        tips = "".join(f"<li>{esc(u)}</li>" for u in meta['tips'])
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
        other = "".join(f'<li><a href="/tools/category/{c}/">{esc(l)}</a></li>'
                        for c, l in self.cats.items() if c != cat)
        seo = f'''<section class="seo-content">
{self.crumbs_html([("1QTools", "/"), (label, url)])}
<h2>{esc(label)} — free online, no sign-up</h2>
<p>{esc(meta['intro'])} 1QTools offers {len(items)} free {esc(label.lower())} that run directly in your browser on phone and desktop.</p>
<h2>Tools in this category</h2><ul>{links}</ul>
<h2>Common uses</h2><ul>{uses}</ul>
<h2>Tips</h2><ul>{tips}</ul>
<h2>Frequently asked questions</h2>{faq_html}
<h2>More tool categories</h2><ul>{other}</ul>
<p><a href="/">Browse all {len(self.tools)} free tools</a></p>
</section>'''
        return url, self.page(title, desc, url, graph, seo,
                              keywords=f"{label.lower()} online free, " + ", ".join(t['name'].lower() for t in items[:6]), share_title=label, og_image=f"{BASE}/og-{cat}.jpg")

    def static_page(self, slug, title, desc, body):
        url = f"{BASE}/tools/{slug}/"
        graph = [self.org(), self.website(),
                 {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title,
                  "description": desc, "inLanguage": "en", "dateModified": self.lastmod},
                 self.crumbs_ld([("1QTools", BASE + "/"), (title.split(" — ")[0], url)])]
        body = re.sub(r'<h2>(.*?)</h2>', r'<h1>\1</h1>', body, count=1, flags=re.S)
        seo = (f'<section class="seo-content static-page">'
               f'{self.crumbs_html([("1QTools", "/"), (title.split(" — ")[0], url)])}'
               f'{body}</section>')
        return url, self.page(title, desc, url, graph, seo, static=True, share_title=title.split(' — ')[0])

    def all_pages(self):
        pages = [("index.html",) + self.home_page()]
        for cat in self.cats:
            url, content = self.category_page(cat)
            pages.append((f"category/{cat}/index.html", url, content))
        for t in self.tools:
            url, content = self.tool_page(t)
            pages.append((f"{t['slug']}/index.html", url, content))
        privacy = '''<h2>Privacy Policy — 1QTools</h2>
<p>1QTools by 1QUANT provides free online tools. Most tools run fully in your browser: files and text you process with them are handled locally on your device and are not uploaded to our servers. The exceptions, each stated on the tool itself, are:</p>
<ul>
<li><strong>Speech to Text:</strong> your browser's speech recognition may send audio to its online speech service (this happens in Chrome).</li>
<li><strong>Backlink Generator:</strong> the website URL you enter is sent to our server, which fetches that site's public title and description to auto-fill the form. Nothing is submitted anywhere automatically.</li>
<li><strong>Library and model downloads:</strong> some tools download processing libraries or AI models from a content delivery network (CDN) to your browser; your files still stay on your device.</li>
</ul>
<h3>Cookies and advertising</h3>
<p>We may use Google AdSense to show advertisements on this website. Google and its partners may use cookies, including the DoubleClick cookie, to serve ads based on your visits to this and other websites. You can opt out of personalised advertising by visiting Google Ads Settings, and you can control cookies in your browser settings.</p>
<h3>Analytics and logs</h3>
<p>We count visits anonymously to understand which tools are used most: the page or tool visited, device type (mobile, tablet or desktop) and the referring website's name. A random ID stored in your browser helps us count unique visitors; it reaches our server only in hashed (SHA-256) form. Your IP address is used only for an in-memory rate limit to prevent abuse and is not written to disk in our analytics. If your browser sends a Do Not Track signal, we do not count your visit.</p>
<p>When a tool hits a JavaScript error in your browser, an anonymous error report (the error message and page path only — never your files or text) may be sent to us so we can fix bugs. Our server may also record standard technical logs for security and reliability. We do not sell personal data.</p>
<h3>Contact</h3><p>Questions about privacy: <a href="mailto:admin@1quant.dev">admin@1quant.dev</a></p>
<p><a href="/">Back to all free tools</a></p>'''
        pages.append(("privacy/index.html",) + self.static_page(
            "privacy", "Privacy Policy — 1QTools by 1QUANT",
            "1QTools privacy policy: most tools run in your browser, files are not uploaded. Exceptions, visit counting, error reports, cookies and AdSense explained.",
            privacy))
        about = f'''<h2>About 1QTools</h2>
<p><strong>1QTools</strong> is the official name of <a href="https://1qtools.com/">1qtools.com</a>. People may also search for it as “1Q Tools” or “QTools”. It is a free online tools website by <a href="{ORG}/">1QUANT</a>, a software company founded by Abubakar. It offers {len(self.tools)} fast, private tools for images, PDFs, video, audio, AI, text, business documents, development and everyday calculations.</p>
<p>Most tools are designed to run fully in your browser so your files stay on your device; the few exceptions state so clearly on the tool. No sign-up and no installation are needed.</p>
<h3>Contact</h3><p>Email: <a href="mailto:admin@1quant.dev">admin@1quant.dev</a> · Instagram: <a href="https://www.instagram.com/1quant.dev/">@1quant.dev</a></p>
<p><a href="/">Browse all free tools</a></p>'''
        pages.append(("about/index.html",) + self.static_page(
            "about", "About 1QTools — Free Online Tools by 1QUANT",
            "1QTools by 1QUANT: free, private online tools for image, PDF, video, audio, AI and business tasks. No sign-up; most tools run in your browser.",
            about))
        terms = '''<h2>Terms of Use — 1QTools</h2>
<p>1QTools by 1QUANT provides free online tools for personal and business use. By using this website you agree to these terms.</p>
<h3>Use of tools</h3>
<p>Tools are provided "as is" without warranties. Always keep a backup of your original files and verify results (especially invoices, resumes and calculations) before relying on them.</p>
<h3>Your files</h3>
<p>Files and text you process with most tools stay on your device; exceptions (speech recognition, backlink website fetch) are stated on the tool. You are responsible for having the right to use the files and content you process. Directory submission through the Backlink Generator must be manual and quality-focused; automated or spammy link building is not permitted and no ranking result is guaranteed.</p>
<h3>Advertising</h3>
<p>This website may show advertisements, including Google AdSense ads. Ad content is provided by third parties.</p>
<h3>Contact</h3><p>Questions: <a href="mailto:admin@1quant.dev">admin@1quant.dev</a></p>
<p><a href="/">Back to all free tools</a> · <a href="/tools/privacy/">Privacy Policy</a></p>'''
        pages.append(("terms/index.html",) + self.static_page(
            "terms", "Terms of Use — 1QTools by 1QUANT",
            "1QTools terms of use: free online tools provided as-is, your files stay on your device, advertising disclosure.",
            terms))
        return pages

    def sitemap(self, pages, lastmods):
        prio_cat = {"ai": "0.9", "image": "0.9", "pdf": "0.9", "business": "0.8",
                    "video": "0.8", "audio": "0.7", "text": "0.7", "dev": "0.7", "calc": "0.8"}
        tool_cat = {t['slug']: t['cat'] for t in self.tools}
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
        for rel, url, _ in pages:
            if url == BASE + "/": pr, cf = "1.0", "daily"
            elif "/category/" in url: pr, cf = "0.8", "weekly"
            elif url.rstrip("/").split("/")[-1] in tool_cat:
                pr, cf = prio_cat.get(tool_cat[url.rstrip("/").split("/")[-1]], "0.7"), "weekly"
            else: pr, cf = "0.5", "monthly"
            lm = lastmods.get(url, self.lastmod)
            slug = url.rstrip("/").split("/")[-1]
            og = f"{BASE}/og-{tool_cat[slug]}.jpg" if slug in tool_cat else f"{BASE}/og.jpg"
            out.append(f"<url><loc>{url}</loc><lastmod>{lm}</lastmod><changefreq>{cf}</changefreq>"
                       f"<priority>{pr}</priority>"
                       f"<image:image><image:loc>{og}</image:loc><image:title>1QTools — Free Online Tools by 1QUANT</image:title></image:image></url>")
        out.append("</urlset>")
        return "\n".join(out) + "\n"

    def manifest(self):
        return json.dumps({
            "name": "1QTools", "short_name": "1QTools",
            "description": f"{len(self.tools)} free online tools by 1QUANT. No sign-up; most tools run in your browser.",
            "start_url": "/", "scope": "/", "display": "standalone",
            "background_color": "#070b1d", "theme_color": "#070b1d", "lang": "en",
            "icons": [{"src": f"{BASE}/favicon.png", "sizes": "512x512",
                       "type": "image/png", "purpose": "any"}]}, indent=1)

def visible_text(page_html):
    txt = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', page_html, flags=re.S)
    txt = re.sub(r'<!--.*?-->', ' ', txt, flags=re.S)
    txt = re.sub(r'<[^>]+>', ' ', txt)
    return re.sub(r'\s+', ' ', html.unescape(txt)).strip()

def audit(pages):
    """pages: list of (rel, url, content). Returns score + issues."""
    issues, titles, descs, page_rows = [], {}, {}, []
    known = {url for _, url, _ in pages}
    for rel, url, content in pages:
        p_issues = []
        def issue(sev, msg, fix=""):
            p_issues.append({"url": url, "severity": sev, "issue": msg, "fix": fix})
        m = re.search(r'<title>(.*?)</title>', content, re.S)
        title = html.unescape(m.group(1)).strip() if m else ""
        if not title: issue("high", "Missing title")
        elif len(title) > 65: issue("medium", f"Title too long ({len(title)} chars)")
        elif len(title) < 15: issue("low", f"Title too short ({len(title)} chars)")
        if title in titles: issue("high", f"Duplicate title with {titles[title]}")
        titles.setdefault(title, url)
        m = re.search(r'<meta name="description" content="([^"]*)"', content)
        desc = html.unescape(m.group(1)) if m else ""
        if not desc: issue("high", "Missing meta description")
        elif len(desc) > 165: issue("medium", f"Description too long ({len(desc)} chars)")
        elif len(desc) < 70: issue("low", f"Description too short ({len(desc)} chars)")
        if desc and desc in descs: issue("medium", f"Duplicate description with {descs[desc]}")
        descs.setdefault(desc, url)
        m = re.search(r'<link rel="canonical" href="([^"]*)"', content)
        if not m: issue("high", "Missing canonical")
        elif m.group(1) != url: issue("high", f"Canonical mismatch: {m.group(1)}")
        h1 = len(re.findall(r'<h1[\s>]', content))
        if h1 != 1: issue("medium", f"H1 count is {h1}, expected 1")
        if 'property="og:title"' not in content: issue("medium", "Missing Open Graph tags")
        if 'property="og:site_name" content="1QTools"' not in content: issue("high", "Brand site_name is not 1QTools")
        if '"name": "1QTools"' not in content or '"QTools"' not in content: issue("high", "WebSite brand/alternateName schema missing")
        if "QuantTools" in title: issue("high", "Old QuantTools brand in title")
        if ('data-share-row' not in content or 'https://wa.me/?text=' not in content
                or 'data-share-copy' not in content
                or urllib.parse.quote(url, safe="") not in content):
            issue("high", "Share buttons missing or not sharing the canonical URL")
        if 'name="viewport"' not in content: issue("high", "Missing viewport meta")
        if '<html lang="en">' not in content: issue("low", "Missing lang=en")
        schema_types = []
        for sm in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', content, re.S):
            try:
                data = json.loads(sm.group(1))
                for node in data.get("@graph", [data]):
                    if node.get("@type"): schema_types.append(node["@type"])
            except Exception:
                issue("high", "Invalid JSON-LD schema")
        if not schema_types: issue("medium", "No structured data (schema)")
        words = len(visible_text(content).split())
        if words < 250: issue("medium", f"Thin content ({words} words)")
        links = re.findall(r'href="(/tools/[^"#?]*)"', content)
        broken = []
        for link in set(links):
            full = BASE + (link if link.endswith("/") or "." in link.rsplit("/", 1)[-1] else link + "/")
            if full not in known and not (WEB / link.replace("/tools/", "", 1)).exists():
                broken.append(link)
        if broken: issue("high", f"Broken internal links: {', '.join(sorted(broken)[:5])}")
        if len(set(links)) < 5: issue("low", f"Few internal links ({len(set(links))})")
        for img in re.findall(r'<img[^>]*>', content):
            if 'alt=' not in img: issue("low", "Image without alt text"); break
        deduct = {"high": 12, "medium": 5, "low": 2}
        score = max(0, 100 - sum(deduct[i["severity"]] for i in p_issues))
        page_rows.append({"url": url, "score": score, "words": words,
                          "title_chars": len(title), "desc_chars": len(desc),
                          "schema": sorted(set(schema_types)),
                          "internal_links": len(set(links)), "issues": len(p_issues)})
        issues.extend(p_issues)
    overall = round(sum(r["score"] for r in page_rows) / len(page_rows)) if page_rows else 0
    return {"score": overall, "pages": len(page_rows), "issues": issues,
            "page_rows": sorted(page_rows, key=lambda r: r["score"])}

def read_existing_pages(expected):
    pages = []
    for rel, url in expected:
        try: pages.append((rel, url, (WEB / rel).read_text()))
        except Exception: pages.append((rel, url, ""))
    return pages

def indexnow_ping(urls, cfg, state):
    if not cfg.get("indexnow") or not urls:
        return {"status": "skipped", "urls": 0}
    key = state.get("indexnow_key") or secrets.token_hex(16)
    state["indexnow_key"] = key
    write_web(f"{key}.txt", key + "\n")
    payload = json.dumps({"host": "1qtools.com", "key": key,
                          "keyLocation": f"{BASE}/{key}.txt",
                          "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"status": f"sent (HTTP {resp.status})", "urls": len(urls)}
    except Exception as e:
        return {"status": f"failed: {type(e).__name__}", "urls": len(urls)}

def backup_files(rels):
    stamp = now_ist().strftime("%Y%m%d-%H%M%S")
    dest = DATA / "seo-backups" / stamp
    saved = 0
    for rel in rels:
        src = WEB / rel
        if src.exists():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / rel); saved += 1
    # keep only the 5 newest backups
    root = DATA / "seo-backups"
    if root.exists():
        for old in sorted(root.iterdir())[:-5]:
            shutil.rmtree(old, ignore_errors=True)
    return saved

def run_agent(force=False, source="manual"):
    cfg = get_config()
    if not force and not cfg.get("auto"):
        return {"skipped": True, "reason": "Auto SEO is OFF in Admin"}
    lock = DATA / "seo.lock"
    DATA.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
    except FileExistsError:
        if lock.stat().st_mtime > __import__("time").time() - 600:
            return {"skipped": True, "reason": "Another SEO run is in progress"}
        lock.unlink(missing_ok=True)
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
    try:
        started = now_ist()
        template = TEMPLATE.read_text()
        app_js = (WEB / "app.js").read_text()
        cats, tools = parse_tools(app_js)
        state = load_json(DATA / "seo-state.json", {})
        today = started.strftime("%Y-%m-%d")
        gen = Generator(template, cats, tools, today)
        new_pages = gen.all_pages()
        expected = [(rel, url) for rel, url, _ in new_pages]
        before = audit(read_existing_pages(expected))
        changed, fixes = [], []
        lastmods = dict(state.get("lastmods", {}))
        if cfg.get("autofix"):
            to_write = []
            for rel, url, content in new_pages:
                try: old = (WEB / rel).read_text()
                except Exception: old = None
                # dateModified churn alone must not count as a change
                norm = lambda s: re.sub(r'"dateModified": "[^"]*"', '"dateModified": "X"', s or "")
                if old is None or norm(old) != norm(content):
                    to_write.append((rel, url, content))
            if to_write:
                backup_files([rel for rel, _, _ in to_write] + ["sitemap.xml"])
            for rel, url, content in to_write:
                if write_web(rel, content):
                    changed.append(url); lastmods[url] = today
            if changed:
                fixes.append(f"Regenerated {len(changed)} page(s) with unique meta, content, schema and internal links")
            if publish_verification(cfg):
                fixes.append("Updated Google/Bing verification meta tags")
            sitemap = gen.sitemap(new_pages, lastmods)
            if write_web("sitemap.xml", sitemap):
                fixes.append(f"Updated sitemap.xml ({len(new_pages)} URLs, real lastmod dates)")
                if BASE + "/" not in changed: changed.append(BASE + "/")
            if write_web("manifest.webmanifest", gen.manifest()):
                fixes.append("Updated web app manifest")
            state["lastmods"] = lastmods
        after_pages = read_existing_pages(expected)
        after = audit(after_pages)
        # First ever run: submit every URL to IndexNow; later only changed ones.
        submit = changed if state.get("indexnow_done") else [url for _, url, _ in new_pages]
        ping = indexnow_ping(submit, cfg, state)
        if ping["status"].startswith("sent"): state["indexnow_done"] = True
        report = {
            "run_at": started.strftime("%Y-%m-%d %H:%M IST"), "source": source,
            "tools": len(tools), "pages": after["pages"],
            "score_before": before["score"], "score": after["score"],
            "issues_before": len(before["issues"]), "issues": after["issues"][:100],
            "issue_count": len(after["issues"]),
            "changed_urls": changed, "fixes": fixes, "indexnow": ping,
            "worst_pages": after["page_rows"][:10],
            "config": {k: cfg[k] for k in ("auto", "autofix", "indexnow")},
            "note": "Submit https://1qtools.com/sitemap.xml in Google Search Console. "
                    "IndexNow covers Bing/Yandex/DuckDuckGo; Google indexing/ranking is Google's decision.",
        }
        history = state.get("history", [])
        history.append({"run_at": report["run_at"], "source": source, "score": after["score"],
                        "changed": len(changed), "issues": len(after["issues"])})
        state["history"] = history[-30:]
        state["last_run"] = report["run_at"]; state["last_score"] = after["score"]
        save_json(DATA / "seo-state.json", state)
        save_json(DATA / "seo-report.json", report)
        return report
    finally:
        lock.unlink(missing_ok=True)

def get_report():
    return load_json(DATA / "seo-report.json", {})

if __name__ == "__main__":
    import sys
    if "--audit-only" in sys.argv:
        template = TEMPLATE.read_text(); cats, tools = parse_tools((WEB / "app.js").read_text())
        gen = Generator(template, cats, tools, now_ist().strftime("%Y-%m-%d"))
        expected = [(rel, url) for rel, url, _ in gen.all_pages()]
        result = audit(read_existing_pages(expected))
        print(json.dumps({"score": result["score"], "pages": result["pages"],
                          "issues": result["issues"][:20]}, indent=1))
    else:
        result = run_agent(force="--force" in sys.argv,
                           source="timer" if "--timer" in sys.argv else "cli")
        print(json.dumps({k: result.get(k) for k in
                          ("skipped", "reason", "run_at", "score_before", "score",
                           "issue_count", "fixes", "indexnow")}, indent=1))
