---
name: design-motion
description: Design or review transitions, interactive diagrams, UI style, reduced motion and animated streaming results in a developer’s application.
---

Start with the user action and the change they need to notice. Inspect the app’s component folder, type scale, semantic colors, interaction patterns and actual API event samples. Reuse the closest existing component. Name the source, destination and observable result of the change. Keep the interface still if movement adds no information.

1. Show the actual task with representative data and a failure state. Use one clear primary action. Establish hierarchy with alignment, spacing and readable type. Reserve accent colors for meaningful changes. Check both light and dark themes at narrow and wide widths.
2. Choose the smallest implementation that fits. Use CSS for simple states, the existing animation library for coordinated changes and the existing scene graph for diagrams. Only add a dependency for a demonstrated gap. Keep labels and native keyboard controls available outside graphics.
3. Keep interaction state independent of animation. Cancel obsolete motion on replacement, navigation and reduced-motion changes. Render the final state immediately for reduced motion. Respect pause and keyboard focus. Avoid autoplay loops.
4. Preserve incoming block order in visible content, DOM and accessible announcements. Test a slow chart followed by fast text, updates, failure and retry. Use the [ordered-event guidance](../team-desk/values.md). Measure first meaningful content and interaction latency before and after using the same trace.
5. Exercise the normal path, interrupted transition, keyboard, touch and reduced-motion path. Provide before and after captures, the measured result and any test gaps. Use the [optional renderer](../prepare-pr/video/README.md) for a requested silent annotated walkthrough from approved images.
