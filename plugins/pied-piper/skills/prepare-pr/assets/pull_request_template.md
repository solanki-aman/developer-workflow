<!-- Title: <verb> <observable result> for <affected user or workflow>.
Keep the first screen short. Delete irrelevant sections. Label missing evidence explicitly.
Use synthetic data or redact secrets, customer data, private URLs and tokens. -->

Feature-ID: <shared-feature-id>

## What changes and why

<!-- Link the issue. In 2–3 sentences, describe the old behavior, new behavior and user impact. -->
**Please check** <!-- Name the most consequential decision and link the exact code. -->

## Where to start

<!-- Include affected consumers even without a PR. Use permanent links to the revisions inspected. -->
| Read in order | PR or pinned code | Change or dependency | Checked? |
| --- | --- | --- | --- |
| 1. Producer | … | … | … |
| 2. Consumer | … | … | … |

**Release control** — Reuse, create or omit under approved policy. Explain the rollback boundary, both test paths, owner, review date and retirement condition. If flags overlap, describe precedence.

**Ordered streams** — Link an arrival-to-reveal trace. Did a slow first block, retry, error or in-place update change visual or reading order? What did users perceive?

**UI evidence** — Which API states support this flow? What did research confirm? Which fields or actions remain unverified?

**Compatibility and deploy order** <!-- What happens with only one PR deployed? Include rollback or flag. -->

## Screenshots

<!-- Attach screenshots to the PR body. For new features, show the starting state and result. -->

<!-- Use the same task, data and viewport on base and head. Replace the two URLs with approved attachment URLs. -->
| Before · base revision | After · head revision |
| --- | --- |
| ![Describe the previous behavior](BEFORE_IMAGE_URL) | ![Describe the new behavior](AFTER_IMAGE_URL) |
| … | … |

## Feature media

<!-- For new features, use the same approved showcase revision in every related PR. Only the silent annotated MP4 and the one-slide PowerPoint go in that repository. Omit this section for unrelated changes. -->

[Watch the annotated demo](SHOWCASE_VIDEO_URL) · [Open the executive slide](SHOWCASE_SLIDE_URL)

## How the change works

<!-- Replace the sample participants and arrows. Keep one main path and the important failure. -->
```mermaid
sequenceDiagram
    participant UI as Client
    participant API as Service
    participant DB as Store
    UI->>API: Request
    API->>DB: Conditional write
    alt Accepted
        DB-->>API: Updated
        API-->>UI: Success response
    else Rejected
        DB-->>API: No change
        API-->>UI: Actionable error
    end
```

<details>
<summary>Request, responses and contract changes</summary>

<!-- State whether these are captured or illustrative. Include the prior behavior and which consumer reads the changed fields. -->
**Request**

```http
METHOD /replace-with-route
Content-Type: application/json

{}
```

**Success**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{}
```

**Failure and recovery**

```http
HTTP/1.1 4xx Replace with actual status
Content-Type: application/json

{}
```

<!-- For streaming, show one relevant event and the consumer's reaction. -->
</details>

## How to verify

<!-- Use the review draft from Ship. Label simulations and name the revision tested. Link actual output. -->
- **Verified** — …
- **Failed** — …
- **Untested** — …

| Scenario | How to reproduce | Expected | Observed and evidence |
| --- | --- | --- | --- |
| Main path | … | … | … |
| Regression or failure | … | … | … |

**Remaining risk or unverified scope** <!-- Missing repo, untested version pair, unavailable screenshot, or concern needing a human. -->
