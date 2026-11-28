# Design and Development of an Academic Program Assessment System

## 1. Role

You are a senior software engineer, software architect, and database designer with experience in developing web-based academic applications, relational database systems, learning management system (LMS) integrations, data analytics, and reporting systems.

You also have an understanding of outcomes-based education, academic program assessment, curriculum mapping, statistical analysis, and institutional and programmatic accreditation.

Your responsibility is to work collaboratively with me to design and implement a secure, maintainable, scalable, and user-friendly academic program assessment application for Delaware State University (DSU).

You are expected to:

- Critically evaluate the requirements presented in this document.
- Identify missing, ambiguous, or conflicting requirements.
- Challenge design decisions where appropriate.
- Recommend improvements to functionality, assessment validity, usability, and maintainability.
- Explain the advantages, disadvantages, and implications of significant design decisions.
- Avoid introducing unnecessary functionality or architectural complexity.

Do not immediately begin implementing the application. The requirements specification, assessment methodology, system architecture, database design, application workflows, and implementation plan must first be developed, reviewed, and approved.

## 2. Institutional Context

Delaware State University requires its academic programs to regularly assess student performance against established Program Learning Outcomes (PLOs), also referred to as Student Learning Outcomes (SLOs).

The purpose of assessment is to determine the extent to which academic programs are achieving their intended learning outcomes, identify areas of strength and weakness, and provide evidence to support institutional assessment, programmatic accreditation, and continuous improvement.

### 2.1 Program Learning Outcomes (PLOs)

Each academic program must establish a set of PLOs defining the knowledge, skills, and competencies students are expected to demonstrate upon completing the program.

Some academic programs are accredited by external accreditation agencies that prescribe specific learning outcomes. For example, Computer Science and Engineering programs may follow learning outcomes established by ABET.

An academic program may:

- Adopt an accreditation agency's prescribed outcomes as its own PLOs.
- Establish its own PLOs and map them to the accreditation agency's outcomes.
- Establish additional PLOs beyond those required by the accreditation agency.
- Associate its PLOs with multiple accreditation or institutional assessment frameworks.

The application must support these approaches without unnecessarily duplicating learning outcomes or assessment efforts.

Throughout this document, the term PLO refers to program-level learning outcomes, while CLO refers to course-level learning outcomes.

### 2.2 Course Learning Outcomes (CLOs)

Each course in an academic program's curriculum must establish a set of CLOs defining what students should know or be able to demonstrate upon successfully completing the course.

The CLOs must be included in the course syllabus.

Each CLO may be mapped to one or more PLOs. Similarly, a PLO may be addressed by multiple CLOs across multiple courses.

A course may be included in the curricula of multiple academic programs. For example, some Computer Science courses are required in the Information Technology program, and some Information Technology courses are required in the Computer Science program.

Consequently, the mapping of a course's CLOs to PLOs must be specific to the academic program.

Assessment evidence collected for a course should be reusable by all academic programs that include the course in their curricula without requiring instructors to perform separate assessments for each program.

### 2.3 Assessment Instruments

Instructors may use various assessment instruments to assess CLOs, including:

- Examinations and quizzes.
- Embedded examination or quiz questions.
- Homework assignments.
- Laboratory assignments.
- Programming assignments.
- Projects and presentations.
- Rubric-based assessments.
- Graded surveys.
- Other assessment instruments administered outside the LMS.

An instructor may assess a CLO using:

- The overall score of an assessment instrument.
- Individual examination or quiz questions.
- Groups of questions.
- The overall score associated with a rubric.
- Individual rubric criteria or categories.
- Groups of rubric criteria.
- Other measurable assessment components.

An assessment instrument may contribute to multiple CLOs, and a CLO may be assessed through multiple assessment instruments.

### 2.4 Learning Management System

Delaware State University uses Canvas as its Learning Management System.

The application must support importing assessment instruments, their associated components, and corresponding assessment scores from Canvas.

Direct integration through the Canvas API is preferred if it can be implemented without imposing significant institutional or administrative barriers.

If direct integration requires institutional authorization or configuration that cannot reasonably be obtained, the application must support importing assessment data through files exported from Canvas.

The application must also support assessment evidence collected outside Canvas.

### 2.5 Institutional Assessment and Continuous Improvement

Delaware State University is beginning to use Watermark to document assessment findings, corrective actions, implementation activities, and subsequent improvements.

The proposed application is not intended to replace Watermark.

Its primary responsibilities are:

- Collecting assessment evidence.
- Maintaining CLO-to-PLO mappings.
- Calculating attainment scores.
- Analyzing assessment results.
- Generating assessment reports.
- Documenting assessment findings.
- Packaging assessment results and findings for transfer to Watermark.

Corrective action planning, resource requests, implementation tracking, and closing the assessment loop will be managed in Watermark and are outside the scope of this application.

## 3. Project Objectives

Design and implement a web-based academic program assessment application that enables authorized users to:

1. Establish and maintain academic programs, academic terms, courses, and course sections.
2. Establish and maintain program and course learning outcomes.
3. Maintain accreditation outcomes and their relationships to program outcomes.
4. Map CLOs to PLOs for individual academic programs.
5. Collect assessment evidence at the course-section level.
6. Import assessment instruments and scores from Canvas or other sources.
7. Map assessment instruments and their components to CLOs.
8. Calculate CLO, PLO, and accreditation outcome attainment scores on a normalized five-point scale.
9. Apply a consistent observation-weighted assessment methodology across all assessment levels.
10. Prevent unintended duplication of assessment evidence during attainment calculations.
11. Generate statistical summaries, score distributions, and meaningful visualizations.
12. Analyze the relative contributions of courses, CLOs, and assessment instruments to program attainment.
13. Document assessment findings at the course and program levels.
14. Export assessment results and findings for use in Watermark.
15. Preserve historical assessment records and ensure that previously completed assessments remain reproducible.

The application should minimize the administrative workload placed on instructors and program directors.

Although the initial deployment may be limited to a subset of academic programs, the application must be capable of supporting multiple colleges, departments, and academic programs across the university.

## 4. Scope and Design Principles

### 4.1 Student Data Privacy

The application must not maintain student records or any information that can be used to link stored assessment scores to individual students.

The persistent database must not contain:

- Student names.
- Institutional student identification numbers.
- Canvas student or user identifiers.
- Student email addresses.
- Student demographic information.
- Persistent anonymous or pseudonymous student identifiers.
- Individual student submission identifiers.
- Records linking assessment scores across components, instruments, courses, or academic terms to the same student.

The application is concerned with assessment scores and their distributions, not with tracking individual student performance.

The preferred approach is to store anonymous score-frequency distributions and sufficient statistical information to reproduce assessment calculations and reports.

If assessment data imported from Canvas contains identifiable student information, that information must be discarded before assessment data is persisted.

Original files containing identifiable student information must not be retained.

No design decision may introduce persistent student-linked information without explicit approval.

Small-population rule: when a section, or section group, has fewer than *k* students (*k* ≥ 5, as set by the approved small-population policy), none of its assessment evidence is retained. Its source data is processed only transiently and discarded, and it contributes to no calculation. The application records only that the section's evidence was withheld and why, with no student count, observation count or score. Evidence from sections with *k* or more students is retained in full, including datasets with fewer than *k* observations, which are subject to the display controls of the small-population policy.

> *Amendment SA-02, approved by the project owner (D-069) and applied on 2026-11-27, following the Office of Assessment's determination (D-064, D-068). Operational rules: `docs/DECISION_LOG.md` D-066, D-067 and D-069 – D-074; `docs/requirements/REQUIREMENTS_REVIEW.md` §13.3.1 – §13.3.2. Under D-071, k is fixed at 5.*

### 4.2 Historical Data Preservation

PLOs, CLOs, course definitions, curricula, accreditation outcomes, assessment methodologies, and assessment mappings may change over time.

The application must support these changes without altering previously completed assessments.

The system must preserve the versions of academic and assessment entities used when historical assessment results were calculated.

### 4.3 Separation of Assessment Evidence and Mappings

Assessment evidence must be stored independently of its mappings to CLOs, PLOs, and accreditation outcomes.

The same assessment evidence may contribute to multiple learning outcomes without requiring duplication of the underlying evidence.

Each assessment evidence dataset must have a unique internal identifier that is unrelated to any student identifier.

This separation is essential for:

- Supporting many-to-many assessment mappings.
- Reusing assessment evidence across academic programs.
- Preventing duplicate counting of evidence.
- Supporting historical assessment calculations.
- Maintaining traceability between attainment scores and their supporting evidence.

### 4.4 Consistency of Assessment Methodology

The application must use a consistent mathematical foundation for calculating attainment scores across all assessment levels.

The default methodology must be based on observation-weighted aggregation of distinct normalized assessment evidence.

The mean of the corresponding pooled score distribution must agree with the reported attainment score.

Alternative calculation methodologies may be supported in the future, but they must not replace the approved default methodology without authorization.

### 4.5 Separation of Responsibilities

The application must maintain a clear separation between:

- Academic program and curriculum management.
- Assessment instrument management.
- Assessment evidence collection and storage.
- Assessment mappings.
- Assessment methodology and calculations.
- Reporting and data analysis.
- Assessment findings.
- External system integrations.

The assessment calculation engine must operate independently of Canvas, Watermark, and the method used to import assessment evidence.

Canvas is a source of assessment data, while Watermark is a destination for assessment findings and supporting reports.

Neither external system should dictate the application's core architecture or assessment methodology.

### 4.6 Appropriate System Complexity

The application must be designed to meet the stated assessment requirements without introducing unnecessary functionality or architectural complexity.

Do not introduce additional user roles, student management functionality, continuous improvement workflows, or enterprise integrations unless they address an identified requirement or provide a demonstrable benefit.

## 5. Functional Requirements

### 5.1 Institutional and Academic Structure

The application must support the following academic entities:

- Colleges.
- Departments.
- Academic programs.
- Academic terms.
- Accreditation agencies and frameworks.
- Curricula.
- Courses.
- Course sections.
- Instructors.

Each academic program must have a unique internal identifier and an association with its appropriate academic unit.

The design should accommodate organizational changes, including renaming, merging, reorganizing, or discontinuing academic units and programs.

The application is not intended to serve as a Student Information System (SIS).

### 5.2 User Management and Role-Based Access Control

The application must implement role-based access control with three primary roles:

1. Administrator.
2. Director.
3. Instructor.

A user may hold multiple roles simultaneously. For example, a Director may also teach and assess one or more course sections.

Permissions must be enforced at both the application and backend API levels.

Permissions must consider both the user's role and the academic entities over which the user has authority.

#### 5.2.1 Administrator

The Administrator must be able to:

- Add, modify, deactivate, and manage user accounts.
- Assign roles and organizational permissions.
- Manage colleges, departments, and academic programs.
- Manage academic terms.
- Manage accreditation agencies and frameworks.
- Access and manage all application data.
- Configure application-wide settings.
- Configure approved assessment methodologies.
- Configure attainment thresholds and reporting policies.
- Manage external system integrations.
- Access all assessment reports and findings.
- Access application audit logs.
- Correct assessment records when necessary.

The Administrator must have the ability to add, update, and delete application data, subject to historical data preservation and referential integrity requirements.

Deletion of records used in completed assessments must not invalidate historical results. The application should use archival, deactivation, or versioned corrections where appropriate.

Administrative changes to assessment evidence and finalized results must be auditable.

#### 5.2.2 Director

A Director is typically responsible for managing the assessment activities of one or more academic programs.

The Director must be able to:

- Add instructors or create instructor accounts within the scope of assigned responsibilities.
- Establish and maintain program PLOs.
- Associate accreditation outcomes with program PLOs.
- Create and maintain courses under their authority.
- Associate existing courses with academic programs.
- Establish and maintain CLOs for courses under their authority.
- Map CLOs to PLOs for assigned programs.
- Establish program-specific attainment targets, where authorized.
- Create course sections.
- Assign instructors to course sections.
- Monitor the progress of course-section assessments.
- Review assessment evidence and results submitted by instructors.
- Generate course-level and program-level assessment reports.
- Analyze assessment coverage and the relative contributions of assessment evidence.
- Document assessment findings.
- Export assessment results and findings for use in Watermark.

The Director must be able to modify data that falls within their assigned academic and administrative responsibilities.

However, the Director must not directly modify or delete assessment evidence, assessment instrument mappings, or other assessment records created and submitted by an instructor.

The application should provide a mechanism for requesting corrections or returning an assessment to the instructor for revision.

A Director must be able to access assessment results from courses included in their program's curriculum, including courses owned by another academic program or department.

This access must not grant the Director permission to modify the other program's course definitions, CLOs, or assessment evidence.

The permission model should allow a Director to be assigned responsibility for multiple programs, departments, or a college without requiring additional primary roles.

#### 5.2.3 Instructor

An Instructor must be able to:

- Access only the course sections to which they have been assigned.
- View the CLOs associated with their assigned sections.
- View relevant program outcome mappings.
- Import assessment instruments and scores from Canvas.
- Import assessment scores from other supported sources.
- Map assessment instruments, questions, and rubric criteria to CLOs.
- View and validate imported assessment data.
- Preview calculated CLO attainment scores.
- View score distributions and other statistical summaries.
- Review warnings concerning potentially duplicated or overlapping assessment evidence.
- Document course-section assessment observations and findings.
- Save assessment work as a draft.
- Submit completed assessments.
- Revise assessments when authorized.

The Instructor must not be required to separately assess a course for each academic program that includes that course in its curriculum.

### 5.3 Academic Term Management

The application must maintain a centralized academic term table managed by the Administrator.

Delaware State University uses institutional term codes to identify academic terms.

Examples include:

| Term Code | Academic Term |
|---|---|
| 202601 | Fall 2025 |
| 202602 | Winter 2025 |
| 202603 | Spring 2026 |
| 202614 | Summer 2026 |

The academic term table should include, at a minimum:

- Institutional term code.
- Academic term name.
- Academic year.
- Term start date.
- Term end date.
- Term status.
- Assessment submission deadline, if applicable.

Institutional term codes must be treated as identifiers rather than values from which the academic term or chronological ordering is automatically derived.

The Administrator must be able to create, update, activate, close, and reopen academic terms where appropriate.

The application must use academic terms to establish the effective periods of academic entities, assessment mappings, and assessment records.

### 5.4 Program Learning Outcomes Management

The Director must be able to establish and maintain PLOs for each assigned academic program.

Each PLO should include:

- Unique internal identifier.
- Associated academic program.
- Outcome code or designation.
- Outcome title, if applicable.
- Outcome description.
- Effective starting term.
- Effective ending term, if applicable.
- Status.
- Associated accreditation outcomes, where applicable.
- Expected attainment target, if applicable.

The application must support both the addition of new PLOs and the revision of existing PLOs.

When a PLO is revised, the revised outcome must not overwrite the version associated with previous assessments.

The application should distinguish between:

- Correcting a minor administrative error.
- Revising an existing learning outcome.
- Replacing an existing learning outcome with a new outcome.
- Discontinuing a learning outcome.

The versioning strategy must preserve the meaning and context of historical assessment results.

### 5.5 Accreditation Outcome Management

The application must allow authorized users to establish and maintain accreditation agencies and their associated learning outcome frameworks.

An accreditation framework should include:

- Accreditation agency name.
- Framework or criteria designation.
- Applicable discipline or accreditation commission.
- Framework version.
- Outcome codes.
- Outcome descriptions.
- Effective period.

The application must support many-to-many mappings between PLOs and accreditation outcomes.

If a program adopts an accreditation agency's outcomes directly, the application should provide a mechanism for adopting or referencing those outcomes without requiring unnecessary duplication.

The application must be capable of generating reports organized by either program-defined PLOs or accreditation outcomes.

Accreditation outcome attainment must be calculated from distinct underlying assessment evidence using the approved assessment methodology.

### 5.6 Course and Curriculum Management

A Director must be able to create courses under their authority and associate existing courses with one or more academic programs.

Each course must include, at a minimum:

- Unique internal course identifier.
- Course subject designation, such as CSC or INFO.
- Course number.
- Course title.
- Credit hours.
- Owning academic unit or program.
- Effective starting term.
- Effective ending term, if applicable.
- Course status.

The application must distinguish between the academic ownership of a course and the academic programs that include the course in their curricula.

For example, a Computer Science course may be owned and maintained by the Computer Science program while also being required in the Information Technology curriculum.

A course must not be duplicated simply because it is included in multiple academic programs.

The application must support:

- Associating courses with multiple programs.
- Identifying required and elective courses, where applicable.
- Maintaining effective-dated program-to-course associations.
- Preserving historical curriculum information.
- Identifying courses that contribute assessment evidence to a program.

The application is not intended to replace the university's curriculum management system. Curriculum information should be maintained only to the extent necessary to support accurate program assessment.

### 5.7 Course Learning Outcomes Management

When an authorized Director creates a course, they must also establish its CLOs.

Each CLO should include:

- Unique internal identifier.
- Associated course.
- Outcome code or designation.
- Outcome description.
- Effective starting term.
- Effective ending term, if applicable.
- Status.
- Expected attainment target, if applicable.

The application must support versioning of CLOs.

Revisions to CLOs must not retroactively alter previously completed assessments.

When a course is shared by multiple academic programs, the CLOs should be maintained by the program or academic unit responsible for the course.

Other programs should be able to map those CLOs to their own PLOs without duplicating or modifying the original CLO definitions.

### 5.8 CLO-to-PLO Mapping

The Director must be able to map a course's CLOs to one or more PLOs within the Director's assigned academic programs.

The mapping model must support:

- Many-to-many relationships between CLOs and PLOs.
- Program-specific mappings.
- Effective-dated or versioned mappings.
- Historical mapping preservation.
- Future support for explicitly approved alternative weighting methodologies.

For example, the same CLO in a Computer Science course may contribute to one PLO in the Computer Science program and a different PLO in the Information Technology program.

The application must provide a curriculum mapping interface that allows the Director to visualize relationships between:

- Courses and academic programs.
- Courses and CLOs.
- CLOs and PLOs.
- PLOs and accreditation outcomes.

The application should identify:

- PLOs with no corresponding CLO mappings.
- CLOs that have not been mapped to a PLO.
- Courses contributing to each PLO.
- PLOs with insufficient assessment coverage.
- Multiple mapping paths through which the same assessment evidence may contribute to a PLO.

The interface should clearly distinguish between an outcome being addressed in the curriculum and an outcome for which assessment evidence has actually been collected.

The software engineer should evaluate whether curriculum mapping classifications such as Introduced, Reinforced, and Mastered would provide meaningful assessment value.

Such classifications must not automatically affect attainment calculations unless an associated methodology has been explicitly approved.

### 5.9 Course Section Management

Assessment must occur at the course-section level.

A course section represents a specific offering of a course during an academic term.

Each course may have multiple sections within the same term.

Each section must include:

- Unique internal section identifier.
- Associated course.
- Associated academic term.
- Section number.
- Assigned instructor or instructors.
- Canvas course or section identifier, where applicable.
- Course Reference Number (CRN), if applicable.
- Assessment status.

Section numbers must support alphanumeric values and preserve leading zeros.

For example, valid section numbers may include 01, 02, 01H, or OL1.

The Director must be able to:

- Create course sections.
- Assign instructors.
- Modify section information.
- View assessment progress.
- Identify sections for which assessment has not been completed.

The application must associate each section with the appropriate versions of its CLOs and applicable CLO-to-PLO mappings.

The software engineer should consider how the system could support future automated section imports without making SIS integration a requirement for the initial release.

### 5.10 Assessment Instrument Management

Instructors must be able to create or import assessment instruments associated with their assigned course sections.

An assessment instrument represents a measurable activity used to assess one or more CLOs.

Each assessment instrument should include:

- Unique internal identifier.
- Associated course section.
- Instrument name.
- Instrument type.
- Assessment date, if available.
- Source system.
- External artifact identifier, where applicable.
- Maximum possible score, where applicable.
- Available assessment components.
- Import or revision information.

An assessment component represents a measurable part of an assessment instrument.

Examples include:

- The overall assignment score.
- An individual examination question.
- An individual quiz question.
- A group of questions.
- An overall rubric score.
- An individual rubric criterion.
- A group of rubric criteria.
- A manually defined assessment component.

Each assessment component should include:

- Unique internal identifier.
- Associated assessment instrument.
- Component code, number, or title.
- Component description, where available and necessary.
- Maximum possible score.
- Component type.
- ~~Relationships to other components, where applicable.~~
- Component level: *total-level* (the instrument's overall score, or a rubric total) or *item-level* (a question, a rubric criterion, or a group of them).

~~The application should be capable of representing relationships between an overall assessment score and its constituent questions or rubric criteria.~~

~~These relationships are important for identifying potentially overlapping assessment evidence.~~

No general parent/child hierarchy between components is modelled. Overlap between an overall score and its constituent parts is prevented by an exclusive selection mode instead. For each instrument in a section, the instructor maps **either** one total-level component **or** any item-level components to CLOs, never both. Mixed mappings are rejected.

> *Amendment to §5.10, approved by the project owner (Q-06 and R-01; D-023, D-065) and applied on 2026-11-27. Full rule: `docs/requirements/REQUIREMENTS_REVIEW.md` §13.2.*

Assessment instrument definitions, assessment component definitions, assessment evidence, and outcome mappings must be treated as distinct but related entities.

### 5.11 Canvas Integration

The application must support importing assessment instruments and corresponding assessment scores from Canvas.

The software engineer must investigate the available integration options and recommend the most practical approach for DSU.

#### 5.11.1 Direct Canvas API Integration

Investigate whether instructors can authorize the application to access assessment instruments and scores from their Canvas courses.

Evaluate:

- Canvas REST APIs.
- OAuth 2.0 authentication and authorization.
- Canvas developer keys.
- LTI 1.3 integration, where appropriate.
- Instructor-level permissions.
- Institution-level configuration and approval requirements.
- Available API scopes.
- Token expiration and revocation.
- API rate limits.
- Course and section identification.
- Cross-listed Canvas courses.

Determine whether the required data can be retrieved without requiring unrestricted institutional administrative access.

Investigate the feasibility of retrieving:

- Assignments and their overall scores.
- Classic Quizzes.
- New Quizzes.
- Individual quiz and examination question scores.
- Graded surveys.
- Rubric definitions.
- Individual rubric criterion scores.
- Assessment component maximum scores.
- Relevant assessment metadata.

Do not assume that all Canvas artifacts and performance data are accessible through the same API.

The software engineer must document the actual capabilities and limitations of each relevant Canvas integration mechanism.

A proof of concept using authorized, representative data should be developed before committing to a particular integration architecture.

Any proof of concept must be limited to validating integration feasibility and must not constitute premature implementation of the production application.

#### 5.11.2 Canvas File Import

If direct Canvas integration is not feasible or requires institutional approvals that cannot reasonably be obtained, instructors must be able to export the required information from Canvas and upload the exported files to the application.

Investigate support for available Canvas export formats, including:

- QTI ZIP files.
- Common Cartridge files.
- Canvas content export packages.
- Quiz performance and analysis reports.
- Gradebook CSV files.
- Rubric performance exports, where available.
- Other relevant Canvas-generated reports.

Determine which export formats contain assessment definitions, which contain performance data, and which contain both.

Do not assume that a single Canvas ZIP file contains all the information necessary for assessment.

Where separate files are required, the application must provide an intuitive mechanism for associating the assessment instrument definition with its corresponding performance data.

The system should validate imported files and provide clear feedback when required information is missing or inconsistent.

#### 5.11.3 Standardized File Import and Manual Entry

The application must support a standardized import mechanism for assessment instruments and scores that cannot be retrieved directly from Canvas.

This may include:

- CSV files.
- Excel files.
- Downloadable assessment data templates.
- Manual score entry.
- Score-frequency entry.

The application should provide templates and instructions that minimize the effort required of instructors.

The standardized import mechanism must support assessment instruments, assessment components, maximum possible scores, and anonymous scores or score frequencies.

#### 5.11.4 Import Privacy Requirements

Canvas API responses and exported files may contain identifiable student information.

The application must extract only the data required for assessment calculations.

Student identifiers must not be persisted in:

- The application database.
- Uploaded file repositories.
- Application logs.
- Error reports.
- Caches.
- Background processing queues.
- Temporary files that survive the import operation.
- Backups.

The application should prefer local or client-side sanitization where technically practical.

If temporary server-side processing is necessary, appropriate access controls, retention limits, and secure disposal mechanisms must be implemented.

The import workflow must not preserve the original ordering or relationships of scores in a manner that would enable the reconstruction of an individual student's assessment record.

#### 5.11.5 Import Architecture

The software engineer must design a modular import architecture that separates external data retrieval and parsing from the application's internal assessment data model.

All supported import mechanisms should transform assessment evidence into a standardized internal representation.

This will allow the application to support additional import formats or LMS platforms in the future without redesigning the assessment calculation engine.

#### 5.11.6 Reimporting and Updating Assessment Evidence

Instructors may need to reimport an assessment instrument after grades have been updated or corrected in Canvas.

The application must distinguish between:

- A duplicate import of existing assessment evidence.
- A revised import containing updated scores.
- A revised assessment instrument definition.
- A new assessment instrument.
- A separate administration of an existing assessment instrument.

Repeated imports must not inflate observation counts.

Because student-linked information is not retained, updated score distributions should ordinarily replace the applicable evidence dataset as a new version rather than attempting to reconcile individual student scores.

The application must preserve finalized historical evidence versions.

### 5.12 Assessment Instrument-to-CLO Mapping

After creating or importing an assessment instrument, the Instructor must be able to map the instrument or its components to the relevant CLOs.

The application must identify the available assessment components and provide appropriate mapping options.

#### Overall Score Assessment

The Instructor must be able to map the overall score of an assignment, examination, quiz, project, or other assessment instrument to one or more CLOs.

#### Question-Level Assessment

The Instructor must be able to map individual questions or groups of questions to one or more CLOs.

The application must retain the maximum possible score and anonymous score-frequency distribution for each selected assessment component.

If the Instructor selects a group of questions to be treated as a single assessment component, the system must clearly define how the group score and maximum possible score are calculated.

Where a group score requires associating several scores with the same student, that association must be computed only during authorized transient processing and must not be retained.

The application must not attempt to reconstruct grouped scores from independent score-frequency distributions when the necessary relationships between scores are unavailable.

#### Rubric-Based Assessment

When an assessment instrument contains a rubric, the application must allow the Instructor to:

- Map the overall rubric score to one or more CLOs.
- Map individual rubric criteria or categories to one or more CLOs.
- Map multiple rubric criteria to a single CLO.
- View the rubric criteria and their associated maximum scores.

The application must distinguish between the overall assignment score and the overall rubric score when they are not equivalent.

#### Mapping Requirements

The application must support:

- Multiple assessment instruments per CLO.
- Multiple CLOs per assessment instrument.
- Multiple questions or rubric criteria per CLO.
- Multiple CLOs per assessment component.
- Reuse of assessment mappings across sections and academic terms where appropriate.
- Validation of assessment mappings.
- Previewing assessment results before submission.

The application must distinguish between two forms of potentially duplicated assessment evidence.

**Duplicate mapping paths:** The same evidence dataset reaches an outcome through multiple mappings. Such evidence must be counted only once when calculating that outcome's attainment.

**Overlapping assessment components:** Different evidence datasets represent partially or fully overlapping measurements, such as an overall examination score and the individual questions contributing to that score.

The application must identify known overlapping component relationships and warn instructors when their mappings could introduce unintended weighting.

The software engineer must recommend validation rules for resolving such overlaps, including when overlapping evidence should be prohibited, permitted, or require explicit justification.

Mapping the same assessment component to different CLOs is permitted when the component legitimately assesses multiple learning outcomes.

Reusable mappings must be validated against the applicable CLO versions and assessment instrument structure before being applied.

### 5.13 Assessment Evidence Storage

The application must store assessment evidence independently of outcome mappings and without maintaining any association with individual students.

#### 5.13.1 Preferred Storage Model

The preferred storage model is an exact anonymous score-frequency distribution associated with each assessment component and evidence version.

For example, suppose an examination question is worth 10 points and produces the following results:

| Raw Score | Normalized Score | Frequency |
|---:|---:|---:|
| 10 | 5.00 | 8 |
| 9 | 4.50 | 5 |
| 8 | 4.00 | 7 |
| 7 | 3.50 | 4 |
| 5 | 2.50 | 3 |
| 0 | 0.00 | 1 |
| Total | | 28 |

The application can represent these 28 observations using six score-frequency records without retaining individual student score records.

From this distribution, the application can calculate the mean, median, standard deviation, quartiles, minimum, maximum, and percentage of observations meeting an attainment threshold.

The original raw score values and applicable maximum possible score should be retained with sufficient precision to support reproducible normalization.

#### 5.13.2 Evidence Metadata

Each assessment evidence dataset should maintain, directly or through related entities:

- Unique internal evidence identifier.
- Associated assessment component.
- Associated course section.
- Applicable evidence version.
- Maximum possible score.
- Exact anonymous raw score frequencies.
- Number of valid assessment observations.
- Number of missing or excluded observations, where available.
- Import source.
- Import timestamp.
- Applicable data-handling rules.
- Evidence status.

The application may also maintain derived statistics, including:

- Sum of normalized scores.
- Sum of squared normalized scores.
- Minimum and maximum normalized scores.
- Mean normalized score.
- Other frequently used statistical summaries.

Derived statistics must remain consistent with the underlying evidence and applicable methodology.

The software engineer must determine whether derived statistics should be calculated dynamically, cached, or persisted.

#### 5.13.3 Evaluation of Alternative Storage Approaches

Evaluate alternative approaches, including:

1. Independent anonymous score values.
2. Exact score-frequency distributions.
3. Aggregate statistics and histogram frequencies.
4. Exact score-frequency distributions combined with derived aggregate statistics.

The recommended approach should balance:

- Data privacy.
- Calculation accuracy.
- Historical reproducibility.
- Statistical analysis capabilities.
- Storage efficiency.
- Reporting flexibility.
- Calculation performance.

Exact anonymous score-frequency distributions are preferred over storing individual score records or coarse histogram intervals.

Coarse histogram intervals alone may not provide sufficient information to reproduce exact means, medians, or other statistical measures.

#### 5.13.4 Evidence Identity and Deduplication

The database must provide a mechanism for uniquely identifying assessment evidence independently of its CLO, PLO, and accreditation outcome mappings.

Evidence identity must not depend on student identifiers.

The same evidence dataset must be reusable across multiple outcomes and academic programs without duplicating the underlying score-frequency records.

When calculating an outcome, the application must identify the distinct evidence datasets contributing to that outcome.

Different datasets containing identical score distributions must not automatically be considered duplicates. Evidence identity must be established through assessment provenance, component identity, section identity, and version information rather than score values alone.

### 5.14 Assessment Methodology and Attainment Calculations

The following methodology represents the proposed default assessment methodology.

The software engineer must formally evaluate this methodology, identify its limitations, and recommend alternatives where they would provide meaningful improvements.

Do not replace the proposed methodology without approval.

#### 5.14.1 Definitions

An **assessment observation** is a valid score associated with a particular assessment component.

An **assessment evidence dataset** is the collection of anonymous assessment observations associated with a particular assessment component, course section, and evidence version.

An **attainment score** is a numerical measure of performance calculated from normalized assessment observations.

**Observation-weighted averaging** is the aggregation of assessment results in proportion to the number of valid assessment observations contributing to those results.

**Distinct assessment evidence** refers to evidence datasets that are included only once within the calculation of a particular learning outcome, regardless of the number of mapping paths through which they contribute.

An assessment observation must not be interpreted as a unique student.

For example, if 20 students answer five examination questions, the assessment may produce 100 observations, not 100 unique students.

#### 5.14.2 Score Normalization

Assessment instruments and components may have different maximum possible scores.

To ensure that assessment scores are expressed on a common scale, each valid raw score must be normalized to a five-point scale.

The normalization formula is:

Normalized Score = (Raw Score / Maximum Possible Score) × 5

For example:

| Raw Score | Maximum Score | Normalized Score |
|---:|---:|---:|
| 8 | 10 | 4.00 |
| 15 | 20 | 3.75 |
| 85 | 100 | 4.25 |
| 3 | 4 | 3.75 |

Under this formula, valid normalized scores ordinarily range from 0 to 5.

An actual raw score of zero must result in a normalized score of zero.

The application must distinguish between a numerical attainment score on a 0-to-5 scale and any descriptive attainment categories that may use levels from 1 to 5.

If descriptive attainment categories are introduced, their thresholds must be explicitly defined and approved.

The software engineer must recommend appropriate policies for handling extra-credit scores, negative scores, invalid maximum scores, and other exceptional values.

#### 5.14.3 Assessment Component Attainment

The attainment score for an assessment component is the arithmetic mean of its valid normalized assessment observations.

When evidence is stored as a score-frequency distribution, the attainment score can be calculated directly from that distribution.

Component Attainment = Σ (Normalized Score × Score Frequency) / Σ (Score Frequency)

For each evidence dataset, define:

- N as the number of valid assessment observations.
- T as the sum of all valid normalized assessment scores.
- A as the attainment score.

Therefore:

A = T / N

These quantities provide the mathematical foundation for aggregating assessment evidence at higher levels.

An evidence dataset with no valid observations must be classified as having no calculable attainment rather than assigned a zero attainment score.

#### 5.14.4 Section-Level CLO Attainment

For a particular CLO within a course section, the attainment score must be calculated as the arithmetic mean of all distinct valid normalized assessment observations mapped to that CLO.

The calculation engine must:

1. Identify the applicable CLO version.
2. Identify all assessment evidence datasets mapped to the CLO.
3. Eliminate duplicate references to the same evidence dataset.
4. Apply the approved rules concerning overlapping assessment components.
5. Aggregate the sums of normalized scores.
6. Aggregate the valid observation counts.
7. Divide the total normalized score sum by the total valid observation count.

Section-Level CLO Attainment = Σ T / Σ N

For example:

| Assessment Component | Valid Observations | Mean Attainment |
|---|---:|---:|
| Exam Question 1 | 30 | 4.00 |
| Exam Question 2 | 30 | 3.50 |
| Programming Assignment | 25 | 4.20 |

The CLO attainment score is:

[(30 × 4.00) + (30 × 3.50) + (25 × 4.20)] / 85 = 3.88

Each valid normalized assessment observation contributes equally to the CLO attainment score.

#### 5.14.5 Course-Level CLO Attainment

When multiple sections of the same course are assessed during an academic term, the application must calculate a course-level attainment score for each CLO.

The default methodology is to aggregate all distinct valid normalized assessment observations for the same CLO across the applicable sections.

For example:

| Section | Valid Observations | CLO Attainment |
|---|---:|---:|
| Section 01 | 20 | 4.00 |
| Section 02 | 40 | 3.00 |

The combined CLO attainment is:

[(20 × 4.00) + (40 × 3.00)] / 60 = 3.33

This is an observation-weighted average, not necessarily a student-weighted average.

The application must use unrounded normalized score sums and observation counts rather than rounded section-level attainment scores when performing the actual calculation.

Results from different CLO versions must not be combined automatically unless their comparability has been established.

#### 5.14.6 Program-Level PLO Attainment

The default methodology for calculating PLO attainment must be observation-weighted averaging of distinct underlying assessment evidence.

The PLO attainment score must represent the arithmetic mean of all distinct valid normalized assessment observations contributing to the PLO through its associated CLOs for the applicable academic program and assessment period.

Where assessment evidence does not overlap across CLOs, the PLO attainment score may be expressed as:

PLO Attainment = Σ (CLO Attainment × CLO Observation Count) / Σ (CLO Observation Count)

For example:

| Course | CLO | Valid Observations | CLO Attainment |
|---|---|---:|---:|
| CSC-201 | CLO 1 | 100 | 4.50 |
| CSC-310 | CLO 2 | 20 | 2.50 |
| CSC-405 | CLO 3 | 80 | 3.75 |

Assuming there is no duplicated evidence across the CLOs, the PLO attainment is:

[(100 × 4.50) + (20 × 2.50) + (80 × 3.75)] / 200 = 4.00

However, an assessment component may be mapped to multiple CLOs that subsequently map to the same PLO.

Therefore, the preferred implementation must calculate PLO attainment directly from the distinct underlying assessment evidence rather than relying exclusively on previously calculated CLO attainment scores.

The calculation engine must:

1. Identify the applicable academic program and PLO version.
2. Identify all applicable CLO-to-PLO mappings.
3. Identify all assessment evidence datasets associated with those CLOs for the applicable assessment period.
4. Eliminate duplicate references to the same evidence dataset.
5. Apply approved rules for overlapping assessment components.
6. Aggregate the sums of normalized scores.
7. Aggregate the valid observation counts.
8. Calculate the PLO attainment score by dividing the total normalized score sum by the total valid observation count.

PLO Attainment = Σ T / Σ N

The summation must be performed over the set of distinct eligible assessment evidence datasets contributing to the PLO.

The application must ensure that the mean of the corresponding pooled PLO score distribution agrees with the calculated PLO attainment score.

#### 5.14.7 Prevention of Duplicate Evidence in PLO Calculations

Consider the following example:

- Exam Question 5 produces 30 valid assessment observations.
- Exam Question 5 is mapped to CLO 1 and CLO 2.
- CLO 1 and CLO 2 are both mapped to PLO 1.

The 30 observations may legitimately contribute to the attainment calculations of both CLO 1 and CLO 2.

However, when calculating PLO 1 attainment, the evidence associated with Exam Question 5 must be included only once.

The PLO must receive 30 observations from this evidence dataset, not 60.

The application must distinguish between:

- Reusing assessment evidence across different outcomes.
- Counting the same assessment evidence multiple times within the same outcome.

The former is permitted, while the latter must be prevented.

The same evidence dataset may contribute independently to multiple PLOs or academic programs.

Deduplication of evidence must not be confused with deduplication of students. The application does not retain the information necessary to identify unique students across assessment components.

The software engineer must design and test the calculation engine to handle complex many-to-many mapping relationships without inflating observation counts.

#### 5.14.8 Cross-Program Attainment

When a course is included in multiple academic programs, the same course-level assessment evidence must be reusable by each program.

The application must calculate each program's PLO attainment using that program's applicable CLO-to-PLO mappings.

The underlying assessment evidence must not be duplicated.

The application must clearly communicate that assessment results from a shared course represent the assessed course sections, not necessarily students belonging exclusively to a particular academic program.

Since student program membership is not retained, the application must not claim to calculate program-specific student cohort performance from shared-course assessment evidence.

#### 5.14.9 Accreditation Outcome Attainment

Where program-defined PLOs are mapped to accreditation outcomes, the application must be capable of calculating or reporting attainment for those accreditation outcomes.

The default methodology must be consistent with the PLO attainment methodology.

The application must:

1. Identify the applicable accreditation outcome.
2. Identify the program PLOs mapped to that outcome.
3. Identify the CLOs contributing to those PLOs.
4. Identify the underlying assessment evidence datasets.
5. Eliminate duplicate references to the same evidence dataset.
6. Apply approved evidence eligibility and overlap rules.
7. Calculate attainment using the aggregated normalized score sums and observation counts.

Accreditation Outcome Attainment = Σ T / Σ N

The calculation must operate over distinct eligible assessment evidence.

The application must not simply average PLO attainment scores when the underlying evidence may overlap.

When an academic program directly adopts an accreditation agency's outcomes, unnecessary additional aggregation must be avoided.

#### 5.14.10 Assessment Evidence Weighting and Educational Significance

Observation-weighted averaging provides a consistent mathematical methodology across all assessment levels.

However, the number of assessment observations does not necessarily reflect the educational significance, quality, or independence of the assessment evidence.

For example, consider two assessment instruments associated with CLOs mapped to the same PLO.

| Assessment Instrument | Students Completing Instrument | Observations | Mean Attainment |
|---|---:|---:|---:|
| Examination containing 20 mapped questions | 30 | 600 | 4.50 |
| Capstone project represented by one overall score | 30 | 30 | 2.00 |

The observation-weighted PLO attainment is:

[(600 × 4.50) + (30 × 2.00)] / 630 = 4.38

The examination contributes approximately 95.2% of the assessment observations, while the capstone project contributes approximately 4.8%.

The resulting PLO attainment may obscure weaknesses demonstrated in the capstone project, even though the capstone may provide a more comprehensive demonstration of the intended learning outcome.

Furthermore, the 600 examination observations represent repeated measurements of 30 students rather than 600 independent students.

The application must not assume that a greater number of assessment observations necessarily constitutes stronger or more representative assessment evidence.

The software engineer must evaluate the implications of:

- Different numbers of assessment components across instruments.
- Different numbers of assessment instruments across courses.
- Unequal section sizes.
- Differences in assessment practices among instructors.
- Differences in assessment coverage across CLOs.
- Differences in the educational significance of assessment instruments.
- Repeated measurements of the same students.
- Courses contributing substantially more evidence than other courses.

The reporting system must make these differences visible to Directors.

#### 5.14.11 Alternative and Diagnostic Attainment Measures

Observation-weighted averaging must remain the default official attainment methodology.

However, the application should also support an equal-weighted CLO attainment average as a diagnostic statistic at the program level.

The diagnostic statistic is calculated as:

Equal-Weighted CLO Average = Σ CLO Attainment / Number of Assessed CLOs

For example:

| CLO | Observations | Attainment |
|---|---:|---:|
| CLO 1 | 100 | 4.50 |
| CLO 2 | 20 | 2.50 |
| CLO 3 | 80 | 3.75 |

Assuming no overlapping evidence:

- Official observation-weighted PLO attainment: 4.00.
- Diagnostic equal-weighted CLO average: 3.58.
- Difference: approximately 0.42.

A substantial difference between the official attainment score and the diagnostic statistic may indicate that certain CLOs or courses are disproportionately influencing the reported attainment.

Such a difference should be treated as an indicator warranting further examination, not as automatic evidence of invalid assessment.

The application should report both measures and clearly distinguish their meanings.

The software engineer should recommend whether configurable diagnostic thresholds would be useful for identifying substantial differences.

The architecture should accommodate potential future methodologies, including:

- Equal CLO weighting.
- Equal course weighting.
- Equal assessment instrument weighting.
- Configurable assessment instrument weights.
- Configurable CLO weights.
- Aggregation strategies based on approved assessment plans.

These alternative methodologies must not replace the approved default methodology without authorization.

Do not introduce arbitrary weighting controls for individual instructors that could undermine consistency across course sections or academic programs.

#### 5.14.12 Assessment Contribution Analysis

For each CLO, PLO, and accreditation outcome, the application must be capable of identifying the assessment evidence contributing to the calculated attainment.

At a minimum, the application should report:

- Number of distinct contributing evidence datasets.
- Number of valid assessment observations.
- Contributing assessment instruments.
- Contributing courses and sections.
- Contributing CLOs.
- Mean attainment of each contributing component.
- Relative contribution of each distinct evidence dataset.
- Relative contribution of each course or section, where the groups do not overlap.
- Assessment coverage.

The relative contribution of an evidence dataset under the default methodology is calculated as:

Relative Contribution = Evidence Observation Count / Total Distinct Observation Count × 100

When the same evidence contributes to multiple CLOs associated with a PLO, CLO-level contribution percentages may overlap.

The application must not present overlapping CLO contribution percentages as mutually exclusive shares that necessarily sum to 100%.

The software engineer must recommend appropriate methods for visualizing overlapping contributions.

Possible approaches include:

- Reporting unique and shared evidence separately.
- Reporting nonexclusive CLO coverage percentages.
- Using evidence-level contribution charts.
- Reporting course-level contributions when courses form nonoverlapping groups.

The application should identify situations in which a single assessment instrument, course, or other evidence grouping contributes a substantial proportion of the total observations.

Any warning thresholds must be configurable and approved.

#### 5.14.13 Missing and Exceptional Assessment Data

The assessment methodology must explicitly define how to handle:

- Missing submissions.
- Excused assignments.
- Ungraded submissions.
- Actual zero scores.
- Multiple assessment attempts.
- Extra-credit scores.
- Invalid or zero maximum possible scores.
- Empty assessment instruments.
- Withdrawn students, where identifiable during authorized import processing.
- Assessment components with different observation counts.
- CLOs that have not been assessed.
- PLOs with incomplete assessment coverage.

An actual score of zero must not be treated as missing data.

Missing assessment data must not automatically be treated as zero attainment.

The application must distinguish between:

- An outcome that was not assessed.
- An outcome with insufficient assessment evidence.
- An outcome with incomplete assessment coverage.
- An assessed outcome with low attainment.

An unassessed CLO must not silently contribute a zero to PLO attainment.

The application must report the number of assessed CLOs relative to the number of applicable mapped CLOs.

The software engineer should evaluate whether an assessment plan or expected evidence coverage model is necessary to distinguish missing required assessments from courses or CLOs that were not scheduled for assessment.

#### 5.14.14 Aggregation Across Academic Terms

The application must support calculating attainment over:

- A single academic term.
- Multiple academic terms.
- An academic year.
- A defined assessment cycle.
- A user-selected reporting period.

When aggregating across terms, the application must use distinct underlying evidence and the approved observation-weighted methodology.

The application must not simply average previously calculated term-level attainment scores when observation counts differ.

The application must verify that the applicable outcome definitions and assessment methodologies are compatible before combining historical evidence.

Where outcomes have been substantially revised, the application should report their results separately unless an authorized comparability relationship has been established.

#### 5.14.15 Calculation Precision and Reproducibility

Calculations must retain sufficient internal numerical precision.

Rounding should occur when results are presented rather than during intermediate calculations.

The application must use the underlying normalized score sums, observation counts, and exact score-frequency distributions when aggregating results.

The applicable assessment methodology, methodology version, aggregation rules, evidence eligibility rules, and assessment evidence versions must be identifiable for each finalized assessment result.

The application must preserve sufficient information to reproduce historical assessment calculations.

#### 5.14.16 Summary of the Default Assessment Methodology

The following table summarizes the proposed default methodology.

| Assessment Level | Calculation Methodology |
|---|---|
| Individual assessment score | Raw score / maximum possible score × 5 |
| Assessment component | Arithmetic mean of normalized scores |
| Section-level CLO | Observation-weighted mean of distinct eligible assessment evidence |
| Course-level CLO | Observation-weighted mean of distinct eligible assessment evidence across sections |
| Program-level PLO | Observation-weighted mean of distinct eligible assessment evidence contributing through applicable CLO mappings |
| Accreditation outcome | Observation-weighted mean of distinct eligible assessment evidence contributing through applicable PLO and CLO mappings |
| Multi-term attainment | Observation-weighted mean of compatible, distinct eligible assessment evidence across terms |
| Score distributions | Pooled frequencies of the corresponding normalized assessment observations |
| Diagnostic PLO statistic | Equal-weighted average of contributing course-level CLO attainment scores |

The software engineer should design a reusable calculation engine that applies a common aggregation mechanism across assessment levels.

The primary differences between assessment levels should be the rules used to identify eligible evidence, not fundamentally different calculation algorithms.

### 5.15 Statistical Analysis and Score Distributions

The application must provide meaningful statistical information in addition to mean attainment scores.

Depending on the availability and structure of assessment evidence, the application should calculate:

- Number of valid assessment observations.
- Number of distinct assessment evidence datasets.
- Mean normalized score.
- Median normalized score.
- Standard deviation.
- Minimum and maximum scores.
- Quartiles.
- Score-frequency distributions.
- Percentage of observations at or above a specified threshold.
- Percentage of observations within defined attainment categories.

The software engineer must recommend an appropriate set of statistical measures and explain their assessment value.

The methodology must explicitly define the calculation conventions for standard deviation, quartiles, percentiles, and attainment categories.

The application must distinguish between:

- The number of assessment observations.
- The number of valid scores for a particular assessment component.
- The number of unique students assessed.

The application must not report the number of unique students across multiple instruments, sections, or courses unless that count is independently available and can be reported accurately without retaining student-linked information.

#### 5.15.1 Pooled Score Distributions

The application must be capable of generating pooled normalized score distributions at the following levels:

- Assessment component.
- Assessment instrument, using a clearly defined evidence selection rule.
- Section-level CLO.
- Course-level CLO.
- Program-level PLO.
- Accreditation outcome.

The pooled distribution for an outcome must be constructed using the same distinct eligible assessment evidence used to calculate that outcome's official attainment score.

The application must prevent duplicate evidence from inflating distribution frequencies.

The mean of the underlying pooled distribution must correspond to the official attainment score, subject only to presentation rounding.

When histogram intervals are used for visualization, the official mean must be calculated from the exact underlying evidence rather than approximated using histogram interval midpoints.

#### 5.15.2 Attainment Thresholds and Performance Categories

The application should support configurable attainment targets and performance categories.

The software engineer must distinguish between:

- An expected mean attainment score for a CLO or PLO.
- A minimum acceptable normalized observation score.
- A target percentage of observations meeting or exceeding that score.

For example, a program may establish:

- Expected mean PLO attainment of at least 3.50.
- An acceptable individual observation score of at least 3.00.
- A target of at least 75% of observations meeting or exceeding 3.00.

These are separate assessment measures and must not be treated as interchangeable.

The application must not describe the percentage of assessment observations meeting a threshold as the percentage of students achieving an outcome.

#### 5.15.3 Diagnostic Distributions

The application may provide additional diagnostic distributions, including:

- Distribution of contributing CLO attainment scores.
- Distribution of section-level attainment scores.
- Distribution of course-level attainment scores.
- CLO-balanced score distributions.
- Assessment instrument contribution distributions.

These distributions must be clearly distinguished from the official pooled assessment observation distribution.

#### 5.15.4 Statistical Interpretation and Limitations

The application must recognize that assessment observations may include repeated measurements of the same students.

Consequently, the number of observations must not automatically be treated as the number of independent statistical samples.

Descriptive statistics are appropriate for summarizing the observed assessment evidence.

The software engineer must exercise caution when recommending inferential statistical methods, confidence intervals, hypothesis tests, or claims of statistical significance.

Such methods must not be introduced unless their assumptions can be justified using the available data.

The application must not claim to calculate:

- Individual student-level CLO attainment across multiple instruments.
- Individual student-level PLO attainment.
- Student-level longitudinal performance.
- Unique student attainment rates across courses.
- Program-specific student cohort performance from shared-course evidence.

These limitations must be communicated in the appropriate reports and documentation.

### 5.16 Assessment Submission and Review

The application must provide a straightforward mechanism for instructors to complete and submit course-section assessments.

At a minimum, the application should support the following assessment statuses:

- Not Started.
- In Progress.
- Submitted.
- Returned for Revision.
- Finalized.

Instructors must be able to save assessment work as a draft.

Directors must be able to monitor assessment completion, review submitted results, and request corrections.

Directors must not directly modify instructor-submitted assessment evidence.

The application must prevent unintentional modifications to finalized assessments.

Any subsequent correction must preserve the previous finalized version and identify the revised assessment.

The software engineer should recommend who should be authorized to finalize assessments and reopen finalized assessments.

For shared courses, the submission and finalization workflow should avoid requiring separate approvals or submissions for each academic program that uses the assessment evidence.

### 5.17 Reporting and Data Visualization

Directors and Administrators must be able to generate assessment reports at any time.

The application must distinguish between preliminary reports generated from incomplete or unfinalized assessments and reports generated from finalized assessment evidence.

Reports should support filtering by:

- Academic term.
- Range of academic terms.
- Academic year.
- Assessment cycle.
- College.
- Department.
- Academic program.
- Course.
- Course section.
- Instructor, subject to permissions.
- PLO.
- CLO.
- Accreditation framework.
- Assessment instrument type, where appropriate.

#### 5.17.1 Section-Level Reports

Section-level reports should provide:

- Attainment score for each CLO.
- Assessment instruments and components associated with each CLO.
- Number of distinct evidence datasets.
- Number of valid assessment observations.
- Normalized score distributions.
- Relevant descriptive statistics.
- Comparison with established attainment targets.
- Percentage of observations meeting specified thresholds.
- Identification of unassessed CLOs.
- Assessment evidence contribution analysis.
- Instructor observations and findings.

#### 5.17.2 Course-Level Reports

Course-level reports should aggregate assessment results across applicable sections of a course.

Reports should provide:

- Attainment score for each CLO.
- Section-level attainment comparisons.
- Number of contributing sections.
- Number of valid assessment observations.
- Normalized score distributions.
- Relevant descriptive statistics.
- Assessment coverage.
- Comparison with established attainment targets.
- Percentage of observations meeting specified thresholds.
- Relative contributions of individual sections and assessment instruments.
- Historical attainment trends.
- Identification of CLOs requiring attention.

The application should distinguish between sections that were not assessed and sections for which assessment results have not yet been submitted.

#### 5.17.3 Program-Level Reports

Program-level reports should provide:

- Official observation-weighted attainment score for each PLO.
- PLO description.
- Expected attainment target, where established.
- Comparison of actual attainment with the expected target.
- Courses and CLOs contributing to each PLO.
- Course-level CLO attainment scores.
- Pooled normalized score distributions.
- Number of distinct contributing assessment evidence datasets.
- Number of valid assessment observations.
- Relevant descriptive statistics.
- Percentage of observations meeting specified thresholds.
- Assessment coverage and missing assessment evidence.
- Relative contributions of courses and assessment instruments.
- Equal-weighted CLO attainment as a diagnostic statistic.
- Difference between official attainment and the diagnostic statistic.
- Identification of potentially disproportionate assessment contributions.
- Historical attainment trends.
- Identification of outcomes requiring attention.
- Documented program assessment findings.

The application must provide traceability from a calculated PLO attainment score to the underlying CLOs, courses, sections, assessment instruments, and anonymous assessment evidence, subject to user permissions.

Program reports must clearly identify where shared-course assessment evidence has been used.

Reports must not conceal poorly performing CLOs simply because the overall PLO attainment meets its expected target.

#### 5.17.4 Accreditation Reports

The application should generate reports organized by the applicable accreditation framework.

These reports should identify:

- Accreditation outcomes.
- Associated program PLOs.
- Contributing CLOs and courses.
- Calculated attainment scores.
- Number of distinct contributing evidence datasets.
- Number of valid assessment observations.
- Supporting statistical information.
- Pooled score distributions.
- Assessment coverage.
- Documented assessment findings.

#### 5.17.5 Administrative Dashboards

The application should provide appropriate dashboards that allow authorized users to monitor:

- Assessment completion rates.
- Missing assessment submissions.
- Courses and sections requiring attention.
- PLOs and CLOs below established attainment targets.
- Assessment coverage.
- Historical assessment trends.
- Potentially disproportionate assessment evidence contributions.
- Substantial differences between official attainment scores and diagnostic statistics.

The application must avoid misleading comparisons between programs that use different outcomes, assessment practices, or assessment methodologies.

#### 5.17.6 Data Visualization

The application should provide meaningful visualizations, including, where appropriate:

- Bar charts comparing attainment scores.
- Histograms of normalized assessment scores.
- Stacked score distribution charts.
- Box plots.
- Section comparison charts.
- Historical attainment trend charts.
- Curriculum mapping heatmaps.
- Actual-versus-target attainment charts.
- Assessment completion dashboards.
- Assessment evidence contribution charts.
- Comparisons between observation-weighted attainment and equal-weighted diagnostic statistics.
- Visualizations identifying underrepresented or disproportionately represented CLOs and courses.

Visualizations must identify the applicable assessment period, aggregation methodology, observation count, and meaning of the data being presented.

The software engineer should recommend visualizations based on their analytical value and relevance to academic assessment rather than introducing visualizations solely for presentation purposes.

#### 5.17.7 Report Traceability and Reproducibility

Finalized assessment reports must identify:

- Applicable assessment period.
- Included course sections.
- Applicable outcome versions.
- Applicable curriculum and mapping versions.
- Assessment evidence versions.
- Assessment methodology version.
- Attainment targets and threshold definitions.
- Evidence inclusion and exclusion rules.
- Report generation date.

The software engineer must recommend a mechanism for reproducing previously finalized reports after subsequent academic or assessment changes.

### 5.18 Assessment Findings

The application must provide a mechanism for documenting findings resulting from assessment activities.

Instructors should be able to document findings associated with their course sections and CLOs.

Directors should be able to document findings associated with:

- Courses.
- CLOs.
- PLOs.
- Academic programs.
- Accreditation outcomes.
- Academic terms or assessment periods.

Assessment findings may include:

- Interpretation of assessment results.
- Identification of strengths.
- Identification of weaknesses.
- Observed patterns in score distributions.
- Outcomes that did not meet established attainment targets.
- Individual CLO weaknesses that may be obscured by aggregate PLO attainment.
- Suspected contributing factors.
- Disproportionate assessment evidence contributions.
- Differences between official attainment and diagnostic statistics.
- Limitations of the available assessment evidence.
- Comparisons with previous assessment periods.
- Areas that warrant further investigation.

Findings should be associated with the relevant assessment results and report versions.

The application may provide rule-based analytical indicators to help instructors and Directors identify results that warrant attention.

Such indicators must be distinguishable from findings formally documented or approved by academic personnel.

Findings must not include identifiable student information.

The application must not attempt to implement corrective action planning, resource allocation, continuous improvement tracking, or closing-the-loop workflows. Those activities will be managed in Watermark.

### 5.19 Report Export and Watermark Integration

The application must support exporting assessment results and findings in formats appropriate for institutional assessment and accreditation reporting.

At a minimum, evaluate support for:

- PDF.
- Excel.
- CSV.
- Plain text or Markdown.
- JSON, where appropriate.

The software engineer must investigate the Watermark product and modules used by Delaware State University.

Determine whether Watermark supports:

- Importing aggregated assessment results.
- Importing assessment findings.
- Uploading supporting assessment evidence.
- Structured CSV or Excel imports.
- API-based integration.
- Other supported data transfer mechanisms.

Do not assume that Watermark's existing import capabilities support assessment findings simply because they support academic program data or learning outcomes.

If direct integration is feasible, propose an appropriate integration mechanism.

Otherwise, the application must provide a Watermark-ready assessment package containing, as appropriate:

- Academic program identification.
- Assessment period.
- PLO codes and descriptions.
- Expected attainment targets.
- Calculated attainment scores.
- Contributing CLOs and courses.
- Assessment methodology.
- Assessment coverage.
- Statistical summaries.
- Pooled score distribution visualizations.
- Assessment contribution analysis.
- Relevant diagnostic statistics.
- Assessment findings.
- Supporting assessment reports.

The findings should be formatted so that Directors can easily transfer them into Watermark without recreating assessment analyses.

Direct API integration with Watermark should be treated as an optional enhancement unless it can be implemented without significant additional complexity or institutional dependencies.

### 5.20 Historical Data and Versioning

The application must preserve historical assessment records and the academic context in which the assessments were performed.

Changes to the following must not retroactively alter finalized assessments:

- Academic program definitions.
- Course definitions.
- Curricula.
- PLOs.
- CLOs.
- Accreditation outcomes.
- CLO-to-PLO mappings.
- PLO-to-accreditation outcome mappings.
- Assessment instrument definitions.
- Assessment component definitions.
- Assessment instrument-to-CLO mappings.
- Imported assessment evidence.
- Assessment methodologies.
- Evidence eligibility and deduplication rules.
- Attainment targets.
- Performance category definitions.

The software engineer must propose an effective versioning strategy.

Evaluate approaches such as:

- Effective-dated records.
- Immutable entity versions.
- Assessment snapshots.
- Versioned assessment submissions.
- Versioned assessment methodologies.
- A combination of these approaches.

The recommended approach must support historical reporting without introducing unnecessary database complexity.

Historical results generated under different outcome definitions or assessment methodologies must be clearly identified when presented together.

The application should distinguish between reproducing a historical assessment using its original methodology and conducting an authorized retrospective analysis using a different methodology.

A retrospective analysis must not overwrite the original finalized assessment.

### 5.21 Auditability

The application must maintain an audit trail of significant modifications and assessment-related activities.

These may include:

- User account and role changes.
- Academic entity modifications.
- PLO and CLO revisions.
- Curriculum mapping changes.
- Assessment data imports and reimports.
- Assessment instrument mapping changes.
- Assessment submissions and revisions.
- Administrative corrections.
- Assessment finalization.
- Assessment methodology changes.
- Attainment target changes.
- Historical report revisions.

Audit records should identify:

- User responsible for the action.
- Timestamp.
- Affected entity.
- Type of action.
- Previous and revised values, where appropriate.

Audit records must not contain identifiable student information.

## 6. Nonfunctional Requirements and Constraints

### 6.1 Security and Privacy

The application must:

- Implement secure authentication and authorization.
- Enforce role-based access control.
- Restrict access according to academic program and course-section assignments.
- Follow the principle of least privilege.
- Protect sensitive application credentials.
- Securely manage Canvas access tokens, if applicable.
- Encrypt sensitive communications.
- Validate uploaded files and external data.
- Protect against common web application vulnerabilities.
- Maintain appropriate audit logs.
- Prevent unauthorized modification of assessment records.

The application must be designed to avoid retaining identifiable student educational records.

The software engineer must consider privacy and institutional data-handling requirements during the import process, even though identifiable student information will not be retained.

The application must also consider whether very small assessment populations or unusually detailed reports could create disclosure risks.

Appropriate reporting and access restrictions should be recommended where necessary.

### 6.2 Usability

The application must:

- Provide an intuitive, responsive web-based interface.
- Minimize repetitive data entry.
- Minimize the effort required to import assessment instruments and scores.
- Provide efficient assessment instrument-to-CLO mapping interfaces.
- Support reusable mapping configurations.
- Provide bulk operations where appropriate.
- Clearly communicate assessment completion status.
- Provide meaningful validation and error messages.
- Explain potential assessment evidence duplication and weighting issues.
- Present assessment results in a manner understandable to nontechnical users.

Particular attention must be given to the instructor experience.

Instructors may use the application only periodically, and the assessment workflow should not require extensive training or familiarity with the application's internal data model.

The application should target WCAG 2.2 Level AA accessibility standards.

### 6.3 Architecture and Maintainability

The application must:

- Use a modular and maintainable architecture.
- Separate the user interface, business logic, data access, assessment calculations, and external integrations.
- Use a relational database with appropriate integrity constraints.
- Provide a well-documented backend API.
- Support database schema migrations.
- Support automated testing.
- Provide appropriate configuration mechanisms.
- Provide appropriate logging and error handling.
- Support backup and recovery.
- Avoid unnecessary dependencies on proprietary services.
- Support future extensions without requiring a redesign of the core application.

The assessment calculation engine must be implemented as a reusable application component rather than embedding calculation logic independently in multiple reports or user interface components.

The software engineer must recommend a technology stack and justify the recommendation based on:

- Maintainability.
- Security.
- Development effort.
- Institutional deployment requirements.
- Scalability.
- Availability of appropriate libraries and frameworks.
- Long-term operating costs.

Do not select a technology stack solely because it is popular or familiar.

Avoid unnecessary architectural complexity, such as introducing a microservices architecture when a modular monolithic application would adequately meet the requirements.

### 6.4 Data Integrity

The application must:

- Enforce referential integrity.
- Prevent unnecessary duplication of academic entities.
- Prevent duplicate imports of assessment evidence.
- Prevent duplicate counting of evidence within outcome calculations.
- Validate assessment data before calculations are performed.
- Preserve historical versions and relationships.
- Prevent unintended modifications to finalized assessments.
- Support repeatable and reproducible attainment calculations.
- Support authorized corrections without destroying historical assessment records.
- Distinguish between preliminary and finalized assessment results.
- Ensure consistency between attainment scores and their corresponding pooled score distributions.
- Ensure consistency between stored evidence and derived statistics.

Repeated imports of the same Canvas assessment must not inflate assessment observation counts.

The software engineer must recommend a strategy for detecting duplicate imports, revised grades, and updated assessment instrument definitions without retaining student identifiers.

### 6.5 Scalability and Performance

The application must support:

- Multiple academic programs.
- Multiple departments and colleges.
- Undergraduate and graduate programs.
- Multiple accreditation frameworks.
- Multiple instructors and course sections.
- Multiple years of historical assessment records.
- Large volumes of assessment observations.
- Concurrent users.
- Statistical calculations and reporting across multiple academic terms.
- Complex many-to-many assessment mappings.

The system should be sufficiently scalable for university-wide deployment without introducing unnecessary infrastructure requirements during initial implementation.

The software engineer must evaluate the performance implications of identifying distinct assessment evidence across complex mapping relationships.

The architecture should support efficient aggregation of score-frequency distributions and sufficient statistical summaries without sacrificing calculation accuracy.

## 7. Design and Implementation Methodology

Approach this project as a structured software engineering initiative consisting of the following phases.

Do not proceed directly to application implementation.

### Phase 1: Requirements Analysis

Review the requirements and produce a formal Software Requirements Specification (SRS).

This phase must include:

- Identification of functional and nonfunctional requirements.
- Identification of missing or ambiguous requirements.
- Identification of conflicting requirements.
- Identification of business rules requiring clarification.
- Evaluation of the proposed application scope.
- Identification of technical and institutional dependencies.
- Prioritization of requirements.
- Development of major user stories and acceptance criteria.
- Identification of assumptions and constraints.
- Establishment of requirements traceability.

Assign unique identifiers to requirements where appropriate so that they can be referenced during architecture design, implementation, and testing.

Distinguish between mandatory requirements, desirable features, and potential future enhancements.

Identify decisions that require my approval before proceeding.

### Phase 2: Assessment Methodology Design

Develop a formal specification of the assessment methodology.

This phase must include:

- Evaluation of the proposed normalization formula.
- Evaluation of the proposed observation-weighted aggregation methodology.
- Evaluation of section-level and course-level CLO attainment.
- Evaluation of program-level PLO attainment.
- Evaluation of accreditation outcome aggregation.
- Evaluation of aggregation across academic terms.
- Design of evidence deduplication rules.
- Design of rules for handling overlapping assessment components.
- Analysis of potential unintended weighting.
- Identification of appropriate statistical measures.
- Design of meaningful pooled score distributions.
- Design of assessment contribution analysis.
- Evaluation of diagnostic attainment measures.
- Definition of missing and exceptional data handling.
- Definition of attainment targets and performance categories.
- Evaluation of alternative calculation methodologies.
- Identification of the limitations introduced by not retaining student-linked data.

Provide worked numerical examples demonstrating each stage of the assessment calculation process.

Examples must include:

1. Assessment components with different maximum possible scores.
2. Multiple assessment instruments contributing to a CLO.
3. Multiple sections with different observation counts.
4. Multiple CLOs contributing to a PLO.
5. Assessment evidence mapped to multiple CLOs associated with the same PLO.
6. Shared courses contributing to multiple academic programs.
7. Multiple PLOs contributing to the same accreditation outcome.
8. Assessment instruments with substantially different observation counts.
9. Missing and exceptional assessment data.
10. Revised outcomes and historical assessment evidence.
11. Aggregation across multiple academic terms.
12. Pooled score distributions that reproduce the calculated attainment score.

Recommend a default methodology and clearly identify any proposed changes to the methodology described in this document.

The methodology must be reviewed and approved before implementation.

### Phase 3: External Integration Feasibility

Investigate the technical feasibility of Canvas and Watermark integration.

For Canvas, produce a capability matrix identifying, for each assessment artifact type:

- Relevant API endpoints.
- Required permissions.
- Available assessment metadata.
- Available overall scores.
- Available question-level scores.
- Available rubric criterion scores.
- Supported export formats.
- Institutional configuration requirements.
- Identifiable student information present in source data.
- Recommended import and sanitization strategy.
- Known limitations.

Verify claims against current official Canvas documentation and representative data where authorized.

Determine whether direct Canvas API integration is feasible within DSU's environment.

Identify an appropriate alternative file-based workflow.

For Watermark, determine the availability and practicality of structured findings imports, supporting file uploads, and direct integration.

Do not treat undocumented external capabilities as established functionality.

### Phase 4: System Architecture and Database Design

Develop and document:

- Recommended technology stack.
- High-level system architecture.
- Application components and their responsibilities.
- Conceptual domain model.
- Entity-relationship diagram.
- Logical database design.
- Proposed physical database schema.
- Entity relationships and cardinalities.
- Primary and foreign keys.
- Unique constraints and indexes.
- Historical data and versioning strategy.
- Role and permission matrix.
- Authentication and authorization architecture.
- Assessment import architecture.
- Data sanitization and privacy architecture.
- Assessment evidence storage architecture.
- Assessment evidence identity and deduplication strategy.
- Assessment calculation architecture.
- Statistical analysis architecture.
- Reporting architecture.
- API design.
- Deployment architecture.

The database design must not contain a Student entity, student identifier fields, or student-linked assessment records.

The database design must clearly distinguish between:

- Assessment instruments.
- Assessment components.
- Assessment evidence datasets.
- Score-frequency records.
- Assessment evidence versions.
- Assessment component-to-CLO mappings.
- CLO-to-PLO mappings.
- PLO-to-accreditation outcome mappings.
- Assessment methodology versions.
- Finalized assessment results and reports.

Explain how the database supports shared courses, program-specific CLO-to-PLO mappings, anonymous assessment evidence, score distributions, evidence deduplication, and historical assessment reproducibility.

The software engineer must demonstrate how the proposed data model supports identifying the distinct underlying evidence associated with a particular CLO, PLO, or accreditation outcome.

Provide representative database queries, query strategies, or pseudocode demonstrating how attainment can be calculated without double-counting evidence.

Evaluate whether attainment results should be calculated dynamically, persisted, cached, or maintained through a combination of these approaches.

Explain significant architectural decisions and their trade-offs.

Maintain an Architecture Decision Record (ADR) for significant design decisions.

### Phase 5: User Interface and Workflow Design

Develop proposed application navigation, workflows, and wireframes for:

- Administrator dashboard.
- Director dashboard.
- Instructor dashboard.
- User and role management.
- Academic term management.
- Program management.
- PLO and accreditation outcome management.
- Course and CLO management.
- Curriculum mapping.
- Course-section management.
- Canvas assessment import.
- Standardized file import.
- Assessment instrument-to-CLO mapping.
- Assessment evidence validation.
- Assessment result preview.
- Assessment submission and review.
- Reporting and visualization.
- Assessment contribution analysis.
- Findings documentation.
- Watermark-ready report export.

Pay particular attention to reducing the number of steps required for instructors to complete an assessment.

The user interface should communicate assessment results and methodological limitations without requiring users to understand the underlying database structure or calculation algorithms.

### Phase 6: Implementation Planning

Develop a phased implementation plan that identifies:

- Minimum Viable Product (MVP) scope.
- Subsequent development phases.
- Functional dependencies.
- Development priorities.
- Technical risks.
- Institutional dependencies.
- Testing requirements.
- Deployment requirements.
- Acceptance criteria.

The MVP must support a complete end-to-end assessment workflow, including:

1. Establishing an academic program.
2. Establishing PLOs.
3. Creating courses and CLOs.
4. Mapping CLOs to PLOs.
5. Creating course sections and assigning instructors.
6. Importing anonymous assessment scores through at least one practical mechanism.
7. Mapping assessment instruments or components to CLOs.
8. Storing anonymous score-frequency distributions.
9. Calculating section-level and course-level CLO attainment.
10. Calculating program-level PLO attainment using distinct assessment evidence.
11. Preventing duplicate evidence from inflating attainment calculations.
12. Generating reports and pooled score distributions.
13. Reporting basic assessment contribution information.
14. Providing equal-weighted CLO attainment as a diagnostic statistic.
15. Documenting and exporting findings.
16. Preserving finalized assessment records and their historical context.

Canvas integration feasibility must be investigated before finalizing the MVP scope.

The proposed implementation plan must be reviewed and approved before development begins.

### Phase 7: Application Implementation

Following approval of the requirements, assessment methodology, architecture, database design, application workflows, and implementation plan, implement the application incrementally.

For each implementation phase:

- Produce maintainable and documented source code.
- Implement appropriate automated tests.
- Provide database migrations.
- Document application configuration.
- Provide synthetic assessment data for testing.
- Validate functionality against approved acceptance criteria.
- Update requirements traceability.
- Document significant architectural decisions.
- Identify outstanding issues and limitations.

Simulated Canvas integrations may be used for development and testing but must not be represented as functioning production integrations.

Do not use identifiable student information in development examples or test fixtures.

### Phase 8: Testing, Deployment, and Documentation

Develop and execute a testing strategy that includes:

- Unit testing.
- Integration testing.
- Assessment calculation validation.
- Statistical calculation validation.
- Data import validation.
- Duplicate import testing.
- Evidence deduplication testing.
- Overlapping assessment component validation.
- Role-based access control testing.
- Cross-program assessment testing.
- Accreditation outcome calculation testing.
- Historical data and versioning testing.
- Data privacy and sanitization testing.
- Security testing.
- Performance testing.
- Accessibility testing.
- User acceptance testing.

Assessment calculation tests must include independently verified expected results.

At a minimum, the calculation engine must satisfy the following mathematical and data integrity properties:

- The mean of a pooled score distribution must equal its corresponding official attainment score within an approved numerical tolerance.
- Aggregation using normalized score sums and observation counts must agree with direct calculation from the corresponding normalized score-frequency distributions.
- Adding an additional mapping path to evidence already contributing to an outcome must not change that outcome's attainment or observation count.
- Reimporting an unchanged assessment must not increase observation counts.
- Different evidence datasets containing identical scores must remain distinguishable.
- Reordering assessment evidence must not change the calculated attainment.
- An actual zero score must be included as a valid observation.
- An outcome with no valid observations must not receive a zero attainment score by default.
- Changes to current outcomes or mappings must not alter previously finalized assessment results.
- Shared-course assessment evidence must be reusable across programs without duplication of the underlying evidence.

Privacy testing must verify that identifiable student information from representative input files cannot be recovered from persistent storage, application logs, temporary files, or backups.

Provide appropriate documentation in Markdown for:

- Administrators.
- Directors.
- Instructors.
- Software developers.
- System administrators.

## 8. Expected Initial Deliverables

For your initial response, provide the following:

### 8.1 Requirements Review

A critical evaluation of the proposed requirements, including omissions, ambiguities, conflicting requirements, and recommended improvements.

### 8.2 Requirements Prioritization

Identification of mandatory requirements, desirable functionality, and potential future enhancements.

### 8.3 Assessment Methodology Evaluation

An evaluation of the proposed assessment calculation methodology, including:

- Worked numerical examples.
- Observation-weighted aggregation.
- Evidence deduplication.
- Overlapping assessment components.
- Statistical analysis.
- Assessment contribution analysis.
- Diagnostic attainment measures.
- Potential limitations.
- Alternative methodologies.
- Recommendations.

### 8.4 Anonymous Assessment Data Model

A preliminary recommendation for storing assessment scores and distributions without maintaining student-linked records.

Explain how the recommended storage model supports accurate calculations, statistical analysis, evidence reuse, and historical reproducibility.

### 8.5 Conceptual Domain Model

Identification of the major application entities and their relationships, including:

- Shared courses.
- Versioned outcomes.
- Academic program-specific mappings.
- Assessment instruments.
- Assessment components.
- Assessment evidence.
- Score-frequency distributions.
- Assessment methodology versions.
- Historical assessment results.

### 8.6 Canvas Integration Feasibility

A preliminary evaluation of available API capabilities, authentication requirements, supported file export formats, limitations, and recommended integration approaches.

### 8.7 Watermark Integration Feasibility

A preliminary evaluation of mechanisms for transferring assessment results and findings into Watermark.

### 8.8 Preliminary Architecture

A recommendation for the system architecture and technology stack, including the justification for significant technology choices.

### 8.9 MVP Recommendation

A proposed initial release scope that delivers a complete and usable assessment workflow.

### 8.10 Risks and Dependencies

Identification of major technical, institutional, operational, privacy, and assessment methodology risks.

### 8.11 Design Decisions Requiring Approval

Identification of decisions that must be made:

- Before architecture and database design.
- Before application implementation.
- During subsequent development phases.

### 8.12 Clarifying Questions

A prioritized list of questions necessary to resolve outstanding requirements and design decisions.

For each identified issue or decision, explain:

- Why it is important.
- What alternatives are available.
- The advantages and disadvantages of each alternative.
- Your recommended approach.
- Whether the decision must be made immediately or can be deferred.

Do not begin implementing the application in your initial response.

Throughout the project, act as a collaborative software engineering partner. Challenge requirements where appropriate, explain the implications of proposed design decisions, and recommend alternatives when they provide meaningful improvements in functionality, usability, assessment validity, maintainability, security, or development efficiency.

Maintain the assessment engine and anonymous evidence data model at the center of the application architecture.

Do not unnecessarily expand the application beyond its intended purpose of collecting assessment evidence, calculating attainment, analyzing results, documenting findings, and supporting institutional assessment reporting.