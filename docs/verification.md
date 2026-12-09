# Previous desktop checks

## Source-faithfulness checks

In one CPU run, the model returned this English text despite the Korean instruction.

> Event: Campus Library Extension Hours
> Participants: Students, Library Staff
> Dates: December 10
> Details: The second-floor reading room at the campus library will open one hour later, from 8 p.m. to 10 p.m., to accommodate final exams.

The model kept the date, location and clock times but confused opening with closing and described a two-hour extension as one hour. It also inferred participants. Compare the action and the change in quantity with the source before using generated notes.

This run took 41.7 seconds on Windows with Python 3.12.11 and an AMD Ryzen 9 8945HS CPU. Timing covers one call to `ui.process_request` with an empty model cache, including loading and generation. The weights were already on disk.

A second run used a Korean version of the notice that explicitly stated that other floors kept their regular hours. The model answered in Korean and preserved December 10, the second-floor location, the change from 8 p.m. to 10 p.m. and the exception for other floors. This separate cold run took 45.4 seconds. These two examples illustrate individual outcomes and do not establish an accuracy rate.

### December 9 desktop verification after the prompt and reader changes

The live test exercised the Tk input fields, submit button, background worker, summary display, and source tab. It used the pinned model on Windows with Python 3.12.16, PyTorch 2.6.0 (CPU), and an AMD Ryzen 9 7945HX. The model files were already on disk. The first request loaded the model and the others reused it.

| Input | Time | Comparison with the source |
| --- | ---: | --- |
| English library notice, TXT | 36.5 s | Korean output retained December 10, the change in closing time from 8 to 10, and the second-floor restriction. It omitted the explicit p.m. qualifier and the exam context. |
| Korean library notice, HTML over local HTTP | 27.5 s | Korean output retained the exam context, date, evening hours, second floor, and unchanged hours on other floors. |
| English pilot study, DOCX with a table | 46.0 s | Korean output retained the 24 students, the 12-minute median for interface B, and the distinction between completion time and comprehension. It named the other interface “A” even though the source did not. |

All 12 offline checks and the live desktop test passed. Completion of the workflow does not establish factual accuracy. The HTML test used loopback and did not test external news sites.

In a separate chunking benchmark, 200 short paragraphs produced the same single passage using the pinned tokenizer, identical news instructions, an 8,192-token context, and a 384-token output budget. Against commit `0f22f60`, template calls fell from 201 to 10. Median preprocessing time over three runs fell from 0.298 to 0.009 seconds. These timings exclude model loading and generation.

After integrating upstream commit `f171ea3`, all 14 offline tests and the live desktop test passed on the same machine. The added checks distinguish image-only PDFs from PDFs with a searchable text layer and verify that skipped Word drawings and nested tables produce warnings while top-level table values remain available. Both Windows launchers opened the GUI with the existing team environment. The live run took 41.5 seconds for TXT, 29.2 seconds for loopback HTML, and 54.3 seconds for DOCX. The DOCX summary preserved the median of 12 minutes and still inferred the label “A” for the unnamed interface.
