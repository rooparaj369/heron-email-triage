# Video Demo Script: Heron Email Triage Pipeline

**Target duration:** 10 minutes
**Recording tool:** Panopto (or a screen recording with voiceover)
**What to show:** The browser with the live dashboard, plus a short look at the code and config

---

## 1. Introduction, Problem and Approach (1:15)

**Show:** The deployed dashboard (https://heron-email-triage-liart.vercel.app)

**Say:**

> Hi, I'm Roopa. This is what I built for the Heron Joinery technical exercise. It's an AI-assisted email triage pipeline.
>
> The idea came from the problem Heron has. You get all sorts of customer emails coming in. Typed messages, scanned letters, WhatsApp photos of broken windows, even handwritten door schedules. Someone has to read each one, work out what's being asked, and pass it on to the right person. I wanted to see if I could automate that first pass.
>
> Before I wrote any code, I went through all four example emails properly, and they're all quite different. Heron 1 is a scanned PDF, so you can't even select the text. Heron 3 forwards some photos but doesn't describe the defects in writing. And Heron 4 has a handwritten schedule with abbreviations like "dorsets" and "cill". So each one has its own challenge.
>
> That's why I went with GPT-4o. It's multimodal, so it can read text, look at images and make sense of handwriting all in one go. If I had tried to build this with traditional rules, like separate OCR, regex patterns and terminology tables, I would probably still be writing rules for edge cases.
>
> Before I show you how it works, one quick note. I used Claude Code as my AI coding assistant on this project. It helped with the scaffolding, writing the pipeline and debugging the deployment. I think working well with AI tools is a real skill, so I wanted to be upfront about it.

---

## 2. How the Pipeline Works (1:15)

**Show:** Open `docs/explainer.html` in the browser, or stay on the dashboard

**Say:**

> So, here's what happens when an email comes in. I'll walk through the explainer I made for this.
>
> *[Scroll to Step 1: "Open the mail"]*
>
> Step one, **open the mail**. The system works out what it's looking at. Is it a text PDF, a scanned document, an image? Text PDFs get parsed normally. Scanned ones have no text to pull out, so they're rendered as images and sent to the AI.
>
> *[Scroll to Step 2: "Read what it can"]*
>
> Step two, **read what it can**. This is the first GPT-4o call. It gets the text and images together and pulls out who the customer is, what the project is, what they need. It also handles informal terminology, so "dorsets" becomes "doorsets", "cill" becomes "sill".
>
> *[Scroll to Step 3: "Fill in a tidy form"]*
>
> Step three, **fill in a tidy form**. However messy the input, everything comes out in the same structured format. Key fields carry a confidence score and where the information came from, like the email body, a photo or a handwritten note.
>
> *[Scroll to Step 4: "Sort into the right bin"]*
>
> Step four, **sort into the right bin**. A second GPT-4o call decides which department should handle it. It routes by intent, not keywords, so "the sash won't stay up" goes to Remedials even though nobody used the word "defect".
>
> *[Scroll to Step 5: "Raise your hand when unsure"]*
>
> Step five, **raise your hand when unsure**. This works in two layers. The AI flags anything it's unsure about, and there are also hard-coded checks in the Python that catch specific things like handwritten content, photo-only defects, and missing information. Those code checks are reliable for what they cover, but they can't catch every mistake.
>
> *[Scroll to Step 6: "Pass it to the right person"]*
>
> And step six, **pass it to the right person**. It recommends a staff member from an editable directory. If the staff list changes, you just update the JSON file. No code changes needed.
>
> I used two separate LLM calls, one for extraction and one for routing, because it keeps each prompt simpler and easier to tune.

---

## 3. Live Demo: Heron 1 (1:00)

**Show:** Click "Heron_1" on the dashboard and wait for the results

**Say:**

> Right, let's see it working. Heron 1 is a sash window remedial enquiry from 21 Alpha Road. It's a scanned PDF, so there's no text to grab. It's basically just a picture of an email.
>
> *[Results appear]*
>
> OK, so it's picked out the customer as Nick and the project as 21 Alpha Road, and it's classified this as a defect report. It's recommending Emma Johnston from Remedials.
>
> And if you look at the human review flag down here, it's saying the specific window details are missing. That's fair, because the email doesn't give much detail. I would much rather it flags that than makes something up.

---

## 4. Live Demo: Heron 2 (0:45)

**Show:** Click "Heron_2"

**Say:**

> Heron 2 is a simpler one. It's a typed email about a top sash that won't stay up, at 212 Mont Cour. This is the sort of email I mentioned earlier.
>
> *[Results appear]*
>
> It's picked up both reference numbers, WA260492 and 126671-168 ERC, and put them together. There's no customer name in this email, and it's correctly recognised that. And it's classed this as a defect report and sent it to Remedials, just from the description of the problem, with confidence at 90%.

---

## 5. Live Demo: Heron 3 (1:15)

**Show:** Click "Heron_3"

**Say:**

> Now this one's more interesting. Heron 3 is an internal email. Shane McLaughlin is forwarding three WhatsApp photos of defects, and there's no written description of what's wrong. It's just the photos.
>
> *[Results appear]*
>
> A couple of things to notice. First, the customer field is null. The system has worked out that Shane McLaughlin is a Heron staff member forwarding the photos, so he isn't the customer. The real customer isn't named anywhere, so it's left the field blank rather than guessing.
>
> It's found three defects just from the photos: scratches, holes and damage on the frames. Each one has its source tagged as "Photograph".
>
> And the human review reasons make sense. There are photos with no written description, no customer identified, and no site address. It's being open about what it doesn't know.

---

## 6. Live Demo: Heron 4 and Limitations (2:30)

**Show:** Click "Heron_4". While it processes, open the original schedule PDF in another tab if you can.

**Say:**

> This is the big one. Heron 4 is a quotation request for 21 doorsets at Murray Cottages in Edinburgh. It has four PDF attachments, 54 pages in total, including photos and a handwritten schedule with all the dimensions and opening directions.
>
> *[Results appear. Scroll through the requirements list.]*
>
> So look at this. It's pulled out 21 separate door requirements from the handwritten schedule, and each one has its own dimensions, opening direction and quantity. Then there's a general specification entry for 44mm thickness and hardwood plant-on mouldings.

*[Point out the confidence scores. Describe the values you see on screen, because they change between runs.]*

> You'll notice the confidence scores are lower here. These are scores the model reports itself, not measured probabilities of being correct. Handwritten input gets lower confidence, and each requirement has a verification note attached.
>
> It's routed this one to Estimating / Commercial and recommended Mark Crilly. Human review has been flagged because of the handwriting, the missing customer details, and the images it didn't process.
>
> *[Show the uncertainties section]*
>
> Down in the uncertainties, it's flagged two things: who the customer is, and the fact that the attachments were truncated. The pipeline could only send 15 of the 56 available images, and it tells you clearly that 41 were left out.
>
> Now, I want to be honest about the limitations. If you compare it with the original schedule *[show the schedule if you can]*, Door 10 came out as 1020 by 2120, but the schedule actually says 1020 by 2100. It also completely missed the "all open in" instruction that covers all the doors. The verification notes say things should be checked, but they don't catch every mistake.
>
> And that's really the point. This isn't meant to replace someone reading the schedule. It does the heavy lifting, so the estimator can review and correct it instead of starting from scratch.
>
> *[If the results are different from this, just describe what you actually see. The output varies between runs.]*

---

## 7. Schema, Staff Config and API (1:15)

**Show:** Expand "Raw JSON Output" on any result, then open `config/staff_directory.json`

**Say:**

> What makes this usable in practice is how easily it plugs into Heron's systems.
>
> First, the output is consistent. Every email, however messy, comes out in the same JSON structure, with 31 request types, four departments, confidence scores and source attribution. If you expand the raw JSON, you can see the full output. That means a CRM or quoting tool could read it directly. The schema is defined in Pydantic, so it's validated before anything is returned.
>
> *[Open config/staff_directory.json]*
>
> Then there's the staff directory, which is just a JSON file. Each person has a name, role, team, responsibilities and specialisms. When triage recommends someone, it matches them against this file and takes their real role and team from here, rather than trusting whatever the LLM said. So if Heron wanted to change who handles remedials, they'd just edit this file. No code changes.
>
> *[Briefly show the API Docs link]*
>
> And finally, the API is how other systems would connect to it. There are nine endpoints, covering things like processing files, running the examples, searching for similar past emails and listing staff. The API Docs link up here opens the interactive documentation.

---

## 8. What's Next and Closing (0:45)

**Show:** The dashboard with a completed result on screen

**Say:**

> So, to wrap up. This takes messy, real-world emails and turns them into structured output with confidence scores. It recommends a department and a person, and it flags anything a human needs to check.
>
> For production, I would connect it to a mailbox so it processes emails as they arrive, add a feedback loop so staff corrections improve future results, and use the cheaper GPT-4o-mini for simple text emails.
>
> It's a proof of concept, but it shows the hardest part, making sense of messy emails, can be done. Most of what's left is connecting it up to Heron's systems. Thanks for watching.

---

## Recording Tips

- **Pause the recording while emails are processing.** Each one takes 10 to 30 seconds, and Panopto lets you pause and resume.
- **Keep the browser zoomed to about 90%** so the whole dashboard fits without scrolling.
- **For Heron 4**, scroll through the requirements list slowly. If you can, have the original schedule PDF open in another tab so you can show them side by side.
- **Describe what's on screen.** Confidence scores and wording will be different each run, so say what you see, not what the script says.
- **Speak naturally.** This is a guide, not a teleprompter. It's fine to ad-lib, go off-script or say "um". Sounding like a real person is better than sounding rehearsed.
- **Say "recommends", not "assigned".** The pipeline suggests a staff member. It doesn't actually assign the work.
