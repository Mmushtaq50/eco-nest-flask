-- =============================================================================
-- database.sql  –  Eco-Nest Sustainable Property Rental System
-- MySQL creation script + sample data (MySQL 8.0+ / MariaDB 10.5+)
--
-- HOW TO IMPORT:
--   mysql -u root -p < database.sql
--
-- PASSWORD NOTE:
--   All demo accounts use the password:  password123
--   The hash below was generated with:
--       from werkzeug.security import generate_password_hash
--       generate_password_hash('password123')
--   It is a valid Werkzeug scrypt hash that check_password_hash() will accept.
-- =============================================================================

DROP DATABASE IF EXISTS econest_db;
CREATE DATABASE econest_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE econest_db;

-- =============================================================================
-- TABLES
-- =============================================================================

CREATE TABLE user (
    id            INT          NOT NULL AUTO_INCREMENT,
    first_name    VARCHAR(50)  NOT NULL,
    last_name     VARCHAR(50)  NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone         VARCHAR(20),
    address       VARCHAR(255),
    role          VARCHAR(20)  NOT NULL DEFAULT 'tenant'
                  CHECK (role IN ('admin','landlord','tenant')),
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
);

CREATE TABLE property (
    id              INT            NOT NULL AUTO_INCREMENT,
    landlord_id     INT            NOT NULL,
    title           VARCHAR(120)   NOT NULL,
    description     TEXT,
    address         VARCHAR(200)   NOT NULL,
    city            VARCHAR(80)    NOT NULL,
    state           VARCHAR(20)    NOT NULL,
    price_per_week  DECIMAL(8,2)   NOT NULL,
    bedrooms        INT            NOT NULL DEFAULT 0,
    bathrooms       INT            NOT NULL DEFAULT 1,
    car_spaces      INT            NOT NULL DEFAULT 0,
    property_type   VARCHAR(30)    NOT NULL DEFAULT 'House'
                    CHECK (property_type IN ('House','Apartment','Townhouse','Studio','Other')),
    lease_term      VARCHAR(50),
    pets_allowed    TINYINT(1)     NOT NULL DEFAULT 0,
    energy_rating   VARCHAR(5),
    eco_score       INT,
    availability    DATE,
    main_image_url  VARCHAR(255),
    agreement_doc   VARCHAR(255),
    energy_cert_doc VARCHAR(255),
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (landlord_id) REFERENCES user(id) ON DELETE CASCADE
);

CREATE TABLE feature (
    id   INT         NOT NULL AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL UNIQUE,
    PRIMARY KEY (id)
);

CREATE TABLE property_feature (
    property_id INT NOT NULL,
    feature_id  INT NOT NULL,
    PRIMARY KEY (property_id, feature_id),
    FOREIGN KEY (property_id) REFERENCES property(id) ON DELETE CASCADE,
    FOREIGN KEY (feature_id)  REFERENCES feature(id)  ON DELETE CASCADE
);

CREATE TABLE enquiry (
    id          INT      NOT NULL AUTO_INCREMENT,
    tenant_id   INT      NOT NULL,
    property_id INT      NOT NULL,
    message     TEXT     NOT NULL,
    status      VARCHAR(20) NOT NULL DEFAULT 'new'
                CHECK (status IN ('new','responded','closed')),
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (tenant_id)   REFERENCES user(id)     ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES property(id) ON DELETE CASCADE
);

CREATE TABLE offer (
    id            INT          NOT NULL AUTO_INCREMENT,
    tenant_id     INT          NOT NULL,
    property_id   INT          NOT NULL,
    proposed_rent DECIMAL(8,2),
    move_in_date  DATE,
    message       TEXT,
    status        VARCHAR(20)  NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending','accepted','rejected')),
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (tenant_id)   REFERENCES user(id)     ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES property(id) ON DELETE CASCADE
);

CREATE TABLE inspection_request (
    id             INT         NOT NULL AUTO_INCREMENT,
    tenant_id      INT         NOT NULL,
    property_id    INT         NOT NULL,
    preferred_date DATE,
    message        TEXT,
    status         VARCHAR(20) NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending','confirmed','cancelled')),
    created_at     DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (tenant_id)   REFERENCES user(id)     ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES property(id) ON DELETE CASCADE
);

CREATE TABLE bookmark (
    id            INT      NOT NULL AUTO_INCREMENT,
    tenant_id     INT      NOT NULL,
    property_id   INT      NOT NULL,
    personal_note TEXT,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (tenant_id)   REFERENCES user(id)     ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES property(id) ON DELETE CASCADE
);

-- =============================================================================
-- SAMPLE DATA
-- Password for ALL accounts:  password123
-- Hash generated with werkzeug.security.generate_password_hash('password123')
-- =============================================================================

SET @pw = 'scrypt:32768:8:1$lNHd039UCeJzRcBD$672c2ae3a4e3fd9439c9f43cd50173f90d52000fab214beccf2edbde31a27e472a8ab4328cdc46cde7d9065a7123ac1284d63ca3334c9a53a15843b00354f251';

INSERT INTO user (first_name, last_name, email, password_hash, phone, address, role) VALUES
('Alice',  'Admin',    'alice@econest.com',  @pw, '0400000001', '1 Admin St, Sydney',        'admin'),
('Bob',    'Boss',     'bob@econest.com',    @pw, '0400000002', '2 Admin Ave, Melbourne',     'admin'),
('Laura',  'Landlord', 'laura@econest.com',  @pw, '0400000003', '3 Landlord Ln, Brisbane',    'landlord'),
('Leo',    'Leaser',   'leo@econest.com',    @pw, '0400000004', '4 Lease Rd, Perth',           'landlord'),
('Tom',    'Tenant',   'tom@econest.com',    @pw, '0400000005', '5 Tenant Tce, Adelaide',     'tenant'),
('Tina',   'Renter',   'tina@econest.com',   @pw, '0400000006', '6 Renter Rd, Hobart',        'tenant');

INSERT INTO feature (name) VALUES
('Solar Panels'),('Rainwater Tank'),('Low-Energy Lighting'),
('Passive Design'),('Water Efficient Fixtures'),('Composting System'),
('Double Glazed Windows'),('EV Charging Point'),('Green Roof'),('Battery Storage');

-- 15 properties — each with a UNIQUE main_image_url
INSERT INTO property (landlord_id,title,description,address,city,state,
    price_per_week,bedrooms,bathrooms,car_spaces,property_type,lease_term,
    pets_allowed,energy_rating,eco_score,availability,
    main_image_url,agreement_doc,energy_cert_doc) VALUES
(3,'Green Sanctuary',       'Beautifully designed sustainable home with solar power and rainwater collection.',
    '12 Green Street','Sydney','NSW',    750,3,2,1,'House',    '12 months',1,'A',94,'2026-06-01','img/house1.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Rainwater Retreat',     'Spacious family home with state-of-the-art rainwater harvesting.',
    '88 River Lane','Brisbane','QLD',   890,4,2,2,'House',    '12 months',0,'A',91,'2026-06-15','img/house2.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Solar Heights Villa',   'Modern villa with rooftop solar array and passive cooling design.',
    '45 Eco Avenue','Melbourne','VIC',  620,2,1,1,'House',    '6 months', 1,'B',88,'2026-07-01','img/house3.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Sunlit Cottage',        'Cosy cottage with EV charging and double-glazed windows.',
    '7 Sunny Drive','Gold Coast','QLD', 580,2,1,1,'House',    '12 months',1,'B',85,'2026-06-10','img/house4.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Leafy Homestead',       'Quiet bushland home with composting system and green roof.',
    '22 Forest Way','Canberra','ACT',   700,3,2,2,'House',    '12 months',0,'A',92,'2026-05-30','img/house5.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Riverside Haven',       'Three-bedroom riverside property with battery storage.',
    '3 Riverbank Rd','Perth','WA',      810,3,2,2,'House',    '12 months',1,'A',89,'2026-07-15','img/house6.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Eco Pod Apartment',     'Compact city apartment with water-efficient fixtures.',
    '101 City Lane','Sydney','NSW',     450,1,1,0,'Apartment','6 months', 0,'B',80,'2026-06-01','img/apt1.jpg',  'docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Urban Green Flat',      'Modern 2-bedroom flat with shared rooftop solar.',
    '55 High Street','Melbourne','VIC', 530,2,1,1,'Apartment','12 months',0,'B',82,'2026-06-20','img/apt2.jpg',  'docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Skyline Eco Suite',     'Penthouse apartment with green roof terrace.',
    '200 Tower Blvd','Brisbane','QLD',  980,3,2,2,'Apartment','12 months',1,'A',93,'2026-08-01','img/apt3.jpg',  'docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Harbor View Apartment', 'Waterfront apartment with passive design and EV charging.',
    '9 Harbor Walk','Sydney','NSW',     870,2,2,1,'Apartment','12 months',0,'A',87,'2026-07-01','img/apt4.jpg',  'docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Twin Gable Townhouse',  'Stylish townhouse with solar panels and composting.',
    '14 Gable Close','Adelaide','SA',   660,3,2,1,'Townhouse','12 months',1,'B',86,'2026-06-05','img/townhouse1.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Courtyard Green Terrace','Terraced townhouse with rainwater tank and courtyard.',
    '32 Terrace Row','Hobart','TAS',    590,2,1,1,'Townhouse','6 months', 0,'B',83,'2026-06-25','img/townhouse2.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Northgate Eco Townhouse','Three-storey townhouse with battery storage.',
    '8 North Gate Lane','Darwin','NT',  720,3,3,2,'Townhouse','12 months',1,'A',90,'2026-07-10','img/townhouse3.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(4,'Minimalist Eco Studio', 'Thoughtfully designed studio with low-energy appliances.',
    '6 Studio Lane','Melbourne','VIC',  350,0,1,0,'Studio',   '3 months', 0,'C',75,'2026-05-28','img/studio1.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf'),
(3,'Garden Studio Retreat', 'Standalone studio in a sustainable garden setting.',
    '18 Garden Path','Byron Bay','NSW', 420,0,1,0,'Studio',   '6 months', 1,'B',78,'2026-06-08','img/studio2.jpg','docs/rental_agreement.pdf','docs/energy_cert.pdf');

INSERT INTO property_feature (property_id,feature_id) VALUES
(1,1),(1,2),(1,3),(1,5),
(2,2),(2,3),(2,6),
(3,1),(3,4),(3,10),
(4,7),(4,8),(4,3),
(5,6),(5,9),(5,2),
(6,1),(6,10),(6,5),
(7,5),(7,3),
(8,1),(8,3),(8,4),
(9,9),(9,7),(9,1),
(10,4),(10,8),(10,5),
(11,1),(11,6),(11,3),
(12,2),(12,3),
(13,10),(13,1),(13,3),
(14,3),(14,5),
(15,2),(15,3);

INSERT INTO enquiry (tenant_id,property_id,message,status) VALUES
(5,1,'Is the property still available? I am very interested.','new'),
(6,1,'Can you confirm the pet policy for this listing?','responded'),
(5,3,'What is the earliest move-in date?','new'),
(6,7,'Is parking available nearby if car space is not included?','closed'),
(5,10,'Does the EV charger support all car types?','new');

INSERT INTO offer (tenant_id,property_id,proposed_rent,move_in_date,message,status) VALUES
(5,1, 730.00,'2026-06-15','I can move in mid-June and maintain the garden.','accepted'),
(6,3, 590.00,'2026-07-01','Happy to sign a 12-month lease.',               'rejected'),
(5,7, 440.00,'2026-06-05','Offering slightly above asking.',                'pending');

INSERT INTO bookmark (tenant_id,property_id,personal_note) VALUES
(5,1, 'Love the eco features and location. Need to confirm pet policy.'),
(5,2, 'Slightly expensive but sustainability features look strong.'),
(6,3, 'Great solar setup. Will call to ask about lease flexibility.'),
(6,7, 'Perfect for solo living. Very affordable.'),
(5,10,'Close to work and has EV charging – top priority.');

INSERT INTO inspection_request (tenant_id,property_id,preferred_date,message,status) VALUES
(5,1,'2026-06-05','Saturday morning works best for me.','confirmed'),
(6,3,'2026-07-03','Any time after noon.',               'pending'),
(5,7,'2026-06-10','Weekday evenings preferred.',         'cancelled');

-- =============================================================================
-- END OF database.sql
-- =============================================================================
