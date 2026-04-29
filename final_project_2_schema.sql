-- 0. Cleanup
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS grade, enrollment, assignment, category, student, class;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. Class Table
CREATE TABLE class (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    course_number VARCHAR(10)  NOT NULL,
    term          VARCHAR(10)  NOT NULL,
    section       INT          NOT NULL,
    description   TEXT,
    UNIQUE KEY uq_class (course_number, term, section)
) ENGINE=InnoDB;

-- 2. Student Table
CREATE TABLE student (
    student_id     INT AUTO_INCREMENT PRIMARY KEY,
    username       VARCHAR(50)  NOT NULL UNIQUE,
    student_id_val VARCHAR(20)  NOT NULL,
    full_name      VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

-- 3. Category Table (many categories per class)
CREATE TABLE category (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    name     VARCHAR(50)   NOT NULL,
    weight   DECIMAL(5, 2) NOT NULL,
    class_id INT           NOT NULL,
    UNIQUE KEY uq_cat_class (name, class_id),
    CONSTRAINT fk_cat_class FOREIGN KEY (class_id) REFERENCES class(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. Assignment Table (many assignments per category)
--    class_id is stored here as well so we can enforce the "no duplicate
--    assignment names within a class" constraint at the database level.
CREATE TABLE assignment (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    point_value INT          NOT NULL,
    category_id INT          NOT NULL,
    class_id    INT          NOT NULL,
    UNIQUE KEY uq_assign_class (name, class_id),
    CONSTRAINT fk_assign_cat   FOREIGN KEY (category_id) REFERENCES category(id) ON DELETE CASCADE,
    CONSTRAINT fk_assign_class FOREIGN KEY (class_id)    REFERENCES class(id)    ON DELETE CASCADE
) ENGINE=InnoDB;

-- 5. Enrollment Table (M:M junction between student and class)
CREATE TABLE enrollment (
    student_id INT NOT NULL,
    class_id   INT NOT NULL,
    PRIMARY KEY (student_id, class_id),
    CONSTRAINT fk_enr_student FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    CONSTRAINT fk_enr_class   FOREIGN KEY (class_id)   REFERENCES class(id)           ON DELETE CASCADE
) ENGINE=InnoDB;

-- 6. Grade Table (M:M junction between student and assignment)
CREATE TABLE grade (
    student_id    INT NOT NULL,
    assignment_id INT NOT NULL,
    points        INT NOT NULL,
    PRIMARY KEY (student_id, assignment_id),
    CONSTRAINT fk_grade_student    FOREIGN KEY (student_id)    REFERENCES student(student_id) ON DELETE CASCADE,
    CONSTRAINT fk_grade_assignment FOREIGN KEY (assignment_id) REFERENCES assignment(id)       ON DELETE CASCADE
) ENGINE=InnoDB;
