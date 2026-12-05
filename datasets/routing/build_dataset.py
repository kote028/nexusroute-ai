"""Original authored examples; no LLM-generated labels or external benchmark claims."""
import json
from pathlib import Path
DATA={
'mathematics':[
'Calculate the sum of 17 and 25.', 'Find the derivative of x squared plus three x.',
'Solve the equation 2x plus 7 equals 19.', 'What is the probability of rolling two sixes?',
'Compute the area of a circle with radius four.', 'Evaluate the integral of cosine x.',
'How much is a 15 percent discount on 80 dollars?', 'Determine the determinant of a two by two identity matrix.'],
'coding':[
'Write a Python function to reverse a list.', 'Debug this JavaScript loop that never terminates.',
'Implement binary search in Rust.', 'Explain why this SQL join produces duplicate rows.',
'Create unit tests for a string parser.', 'Refactor a recursive factorial function into an iterative implementation.',
'Fix a TypeScript type error in a generic map function.', 'Design a thread safe queue in Java.'],
'summarization':[
'Summarize this article about renewable energy in two sentences.', 'Condense the meeting transcript into key decisions.',
'Give a brief overview of this long research report.', 'Produce an executive summary of the quarterly update.',
'Reduce this customer interview to its main themes.', 'Provide a concise recap of the lecture notes.',
'Write a short abstract for the following technical document.', 'Distill the central argument of this essay.'],
'factual':[
'Who wrote Pride and Prejudice?', 'What is the capital city of Peru?',
'When did the first moon landing occur?', 'Which element has the chemical symbol Fe?',
'Where is Mount Kilimanjaro located?', 'Name the largest planet in the solar system.',
'How many bones are in a typical adult human skeleton?', 'Who discovered penicillin?'],
'extraction':[
'Extract all email addresses from this paragraph.', 'Return the invoice number and total from this receipt.',
'Identify the named people mentioned in the supplied passage.', 'Pull the publication date from this document header.',
'List every telephone number appearing in this message.', 'Retrieve the shipping address from the order text.',
'Find the product identifiers in these log lines.', 'Copy the company names from the attached biography.'],
'classification':[
'Classify this review as positive or negative.', 'Label this email as spam or legitimate.',
'Assign this support ticket to billing or technical help.', 'Determine whether this sentence is a question or a statement.',
'Categorize the news story as sports politics or business.', 'Mark the following claim as an opinion or a fact.',
'Choose the language of this sentence from French and Spanish.', 'Tag this product description as clothing or electronics.'],
'logical_reasoning':[
'If every bird has wings and a robin is a bird, what follows?', 'Alice is taller than Bob and Bob taller than Cara; who is shortest?',
'A box is either red or blue and it is not blue. Deduce its color.', 'Can these premises all be true without contradiction?',
'Find the next term in the pattern A C F J.', 'Three people make conflicting claims; determine which one can be honest.',
'If the alarm rings only when smoke is detected, does silence imply no smoke?', 'Arrange five tasks given that each prerequisite must occur first.']}

def build():
 rows=[]
 for label,prompts in DATA.items():
  for i,prompt in enumerate(prompts):
   rows.append({'id':f'{label}-{i}','group':f'{label}-authored-{i}','task':label,'text':prompt})
 return rows
if __name__=='__main__':
 Path(__file__).with_name('examples.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in build()))
