# Structured Answers for Policy-Specific Questions

## Problem Statement
Policy-specific questions were generating long, unstructured text responses without flip cards or collapsible sections, making them hard to read and digest.

## Solution Overview
Implemented a **3-tier response system** that automatically structures answers based on length and complexity:

1. **Short Answers (< 250 words)** - Direct answer with flip card examples
2. **Medium Answers (300-600 words)** - Flip card sections for key points
3. **Long Answers (600+ words)** - Accordion/collapsible sections

---

## Implementation Details

### 1. **Short Answers with Flip Cards** (Existing - Enhanced)
**When**: Specific feature questions (e.g., "What is copayment?", "Explain maternity coverage")

**Structure**:
```
[2-3 sentence direct answer explaining the term]

### Practical Examples
[4-6 flip cards showing real-life scenarios]
```

**Example Output**:
- **Front of card**: "Hospital Stay - ₹1 Lakh Bill"
- **Back of card**: "With 10% copayment, you pay ₹10,000 and insurance covers ₹90,000"

---

### 2. **Medium Answers with Flip Card Sections** (NEW)
**When**: Complex questions requiring 300-600 word answers (e.g., "What are the claim procedures?", "Explain all waiting periods")

**Structure**:
```
[Brief 2-3 sentence introduction]

### Key Information
[4-8 flip cards, each covering one major aspect]

[Brief 1-2 sentence conclusion]
```

**Flip Card Format**:
- **Front**: Concise heading (≤50 chars) - e.g., "Initial Waiting Period", "Pre-existing Conditions"
- **Back**: Detailed explanation (≤80 words) with specific policy information

**Example Questions**:
- "What are all the exclusions in this policy?"
- "Explain the claim settlement process in detail"
- "What coverage does this policy provide?"
- "Tell me about all the waiting periods"

---

### 3. **Long Answers with Accordion Sections** (NEW - Alternative)
**When**: Very detailed questions requiring 600+ word answers (e.g., "Explain all terms and conditions", "What are all benefits and limitations?")

**Structure**:
```html
<style>
.accordion-item { margin-bottom: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.5rem; overflow: hidden; }
.accordion-header { background: #f9fafb; padding: 1rem; cursor: pointer; font-weight: 600; }
.accordion-content { padding: 1rem; display: none; }
.accordion-content.active { display: block; }
</style>

<div class="accordion-item" onclick="this.querySelector('.accordion-content').classList.toggle('active');">
  <div class="accordion-header">
    📋 Section Title
    <span class="accordion-icon">▼</span>
  </div>
  <div class="accordion-content">
    [Detailed content for this section]
  </div>
</div>
```

**Example Questions**:
- "Explain all exclusions and their conditions in detail"
- "What are all the benefits, sub-limits, and restrictions?"
- "Tell me everything about waiting periods, conditions, and exceptions"

---

## How It Works

### Backend (prompts.py)
The `POLICY_QA_PROMPT` now includes intelligent detection logic:

```python
POLICY_QA_PROMPT = """
...
**IF the question asks about a SPECIFIC FEATURE**:
- Use flip cards for practical examples

**IF the answer will be LONGER THAN 300 WORDS**:
- Break down into flip card sections
- Each card = one major aspect

**ALTERNATIVE: ACCORDION/COLLAPSIBLE SECTIONS** (600+ words):
- Use accordions for extensive detail
- 3-6 accordion items
...
"""
```

The AI model (Gemini) automatically:
1. Detects the question type and expected answer length
2. Chooses the appropriate format (direct + examples, flip card sections, or accordions)
3. Generates structured HTML/CSS with the content

### Frontend (App.js)
Already supports the structured output via:
- `dangerouslySetInnerHTML` renders HTML/CSS from backend
- Flip cards work via CSS `:hover` pseudo-class
- Accordions work via inline `onclick` handlers

---

## Examples

### Example 1: Medium Answer with Flip Card Sections

**Question**: "What are the different types of coverage provided by this policy?"

**Response**:
```
This policy provides comprehensive coverage across hospitalization, pre/post care,
and special benefits. Let me break down the key coverage types:

### Key Coverage Types

<style>
.flip-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }
.flip-card { width: 100%; perspective: 1000px; }
[... rest of flip card CSS ...]
</style>

<div class="flip-grid">
  <div class="flip-card">
    <div class="flip-inner">
      <div class="flip-front">Hospitalization Coverage</div>
      <div class="flip-back">Covers room rent up to ₹6,000/day, ICU charges, surgeon fees,
      and all medical expenses during hospital stay. No sub-limits on specific treatments.</div>
    </div>
  </div>

  <div class="flip-card">
    <div class="flip-inner">
      <div class="flip-front">Pre & Post Hospitalization</div>
      <div class="flip-back">60 days pre-hospitalization expenses (tests, consultations)
      and 180 days post-hospitalization follow-ups are fully covered.</div>
    </div>
  </div>

  [4-6 more cards covering Day Care, Ambulance, Maternity, etc.]
</div>

This policy provides comprehensive protection across all major medical scenarios.
```

---

### Example 2: Long Answer with Accordion

**Question**: "Explain all the exclusions and waiting periods in detail"

**Response**:
```html
This policy has several exclusions and waiting periods you should be aware of.
I've organized them into sections below for clarity:

<style>
.accordion-item { margin-bottom: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.5rem; }
[... rest of accordion CSS ...]
</style>

<div class="accordion-item" onclick="this.querySelector('.accordion-content').classList.toggle('active');">
  <div class="accordion-header">
    ⏳ Initial Waiting Periods
    <span class="accordion-icon">▼</span>
  </div>
  <div class="accordion-content">
    <p><strong>30-day initial waiting period:</strong> All non-emergency treatments
    require a 30-day waiting period from policy start date...</p>
    [More details...]
  </div>
</div>

<div class="accordion-item" onclick="this.querySelector('.accordion-content').classList.toggle('active');">
  <div class="accordion-header">
    🏥 Pre-existing Disease Exclusions
    <span class="accordion-icon">▼</span>
  </div>
  <div class="accordion-content">
    [Detailed content about PED waiting periods...]
  </div>
</div>

[3-6 more accordion sections...]
```

---

## Benefits

1. **Better Readability**: Long answers broken into digestible chunks
2. **Interactive Experience**: Users can explore sections they're interested in
3. **Consistent Format**: All policy answers follow similar structure
4. **Mobile Friendly**: Flip cards and accordions work well on small screens
5. **No Frontend Changes**: All logic handled in backend prompts

---

## Testing Recommendations

### Test Cases:

1. **Short Answer Test**:
   - Question: "What is copayment in this policy?"
   - Expected: Direct answer + 4-6 flip cards with examples

2. **Medium Answer Test**:
   - Question: "What are all the waiting periods?"
   - Expected: Introduction + 4-8 flip card sections + conclusion

3. **Long Answer Test**:
   - Question: "Explain all exclusions, waiting periods, and sub-limits in detail"
   - Expected: Accordion sections with expandable content

4. **Edge Case Test**:
   - Question: "What is the premium?" (very short answer)
   - Expected: Simple text answer without flip cards

---

## Future Enhancements

1. **Auto-collapse accordions**: Only keep first section open by default
2. **Smooth animations**: Add CSS transitions for accordion expansion
3. **Icons in flip cards**: Add relevant emojis/icons to flip card fronts
4. **Color coding**: Different colored flip cards for benefits vs. limitations
5. **Search within long answers**: Add a search box for 600+ word responses
6. **Summary cards**: Add a "Quick Summary" flip card at the top of long answers

---

## Configuration

All configuration is in: `backend/prompts.py`

Key variables to adjust:
- **Word count thresholds**: Currently 300 for medium, 600 for long
- **Number of flip cards**: Currently 4-8 for medium answers
- **Flip card dimensions**: Currently 180px minimum width, 170px height
- **Character limits**: Front (≤50 chars), Back (≤80 words)

To adjust, edit the `POLICY_QA_PROMPT` template in `prompts.py`.
