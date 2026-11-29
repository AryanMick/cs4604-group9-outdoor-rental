-- MySQL dump 10.13  Distrib 8.4.13, for macos15.8 (arm64)
--
-- Host: 127.0.0.1    Database: group9_pristine_final_20261129
-- ------------------------------------------------------
-- Server version	8.4.13

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `admin`
--

DROP TABLE IF EXISTS `admin`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admin` (
  `admin_id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(80) NOT NULL,
  `last_name` varchar(80) NOT NULL,
  PRIMARY KEY (`admin_id`),
  CONSTRAINT `admin_first_name_not_blank` CHECK ((trim(`first_name`) <> _utf8mb4'')),
  CONSTRAINT `admin_last_name_not_blank` CHECK ((trim(`last_name`) <> _utf8mb4''))
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `admin_privileges`
--

DROP TABLE IF EXISTS `admin_privileges`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admin_privileges` (
  `admin_id` int NOT NULL,
  `privilege` varchar(60) NOT NULL,
  PRIMARY KEY (`admin_id`,`privilege`),
  CONSTRAINT `privileges_admin_fk` FOREIGN KEY (`admin_id`) REFERENCES `admin` (`admin_id`),
  CONSTRAINT `privilege_not_blank` CHECK ((trim(`privilege`) <> _utf8mb4''))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_account`
--

DROP TABLE IF EXISTS `auth_account`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_account` (
  `account_id` int NOT NULL AUTO_INCREMENT,
  `email` varchar(254) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` varchar(20) NOT NULL,
  `customer_id` int DEFAULT NULL,
  `employee_id` int DEFAULT NULL,
  `manager_id` int DEFAULT NULL,
  `admin_id` int DEFAULT NULL,
  PRIMARY KEY (`account_id`),
  UNIQUE KEY `auth_email_unique` (`email`),
  UNIQUE KEY `customer_id` (`customer_id`),
  UNIQUE KEY `employee_id` (`employee_id`),
  UNIQUE KEY `manager_id` (`manager_id`),
  UNIQUE KEY `admin_id` (`admin_id`),
  CONSTRAINT `auth_admin_fk` FOREIGN KEY (`admin_id`) REFERENCES `admin` (`admin_id`),
  CONSTRAINT `auth_customer_fk` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`),
  CONSTRAINT `auth_employee_fk` FOREIGN KEY (`employee_id`) REFERENCES `employee` (`employee_id`),
  CONSTRAINT `auth_manager_fk` FOREIGN KEY (`manager_id`) REFERENCES `manager` (`manager_id`),
  CONSTRAINT `auth_email_not_blank` CHECK ((trim(`email`) <> _utf8mb4'')),
  CONSTRAINT `auth_role_link_valid` CHECK ((((`role` = _utf8mb4'CUSTOMER') and (`customer_id` is not null) and (`employee_id` is null) and (`manager_id` is null) and (`admin_id` is null)) or ((`role` = _utf8mb4'EMPLOYEE') and (`customer_id` is null) and (`employee_id` is not null) and (`manager_id` is null) and (`admin_id` is null)) or ((`role` = _utf8mb4'MANAGER') and (`customer_id` is null) and (`employee_id` is null) and (`manager_id` is not null) and (`admin_id` is null)) or ((`role` = _utf8mb4'ADMIN') and (`customer_id` is null) and (`employee_id` is null) and (`manager_id` is null) and (`admin_id` is not null)))),
  CONSTRAINT `auth_role_valid` CHECK ((`role` in (_utf8mb4'CUSTOMER',_utf8mb4'EMPLOYEE',_utf8mb4'MANAGER',_utf8mb4'ADMIN')))
) ENGINE=InnoDB AUTO_INCREMENT=125 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `business`
--

DROP TABLE IF EXISTS `business`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `business` (
  `business_id` int NOT NULL AUTO_INCREMENT,
  `business_name` varchar(120) NOT NULL,
  `address` varchar(255) NOT NULL,
  PRIMARY KEY (`business_id`),
  CONSTRAINT `business_address_not_blank` CHECK ((trim(`address`) <> _utf8mb4'')),
  CONSTRAINT `business_name_not_blank` CHECK ((trim(`business_name`) <> _utf8mb4''))
) ENGINE=InnoDB AUTO_INCREMENT=22 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `cart`
--

DROP TABLE IF EXISTS `cart`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `cart` (
  `cart_id` int NOT NULL AUTO_INCREMENT,
  `customer_id` int NOT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`cart_id`),
  UNIQUE KEY `cart_customer_unique` (`customer_id`),
  CONSTRAINT `cart_customer_fk` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`)
) ENGINE=InnoDB AUTO_INCREMENT=9003 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `cart_item`
--

DROP TABLE IF EXISTS `cart_item`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `cart_item` (
  `cart_item_id` int NOT NULL AUTO_INCREMENT,
  `cart_id` int NOT NULL,
  `equipment_id` int NOT NULL,
  `start_at` datetime NOT NULL,
  `end_at` datetime NOT NULL,
  PRIMARY KEY (`cart_item_id`),
  UNIQUE KEY `cart_item_equipment_unique` (`cart_id`,`equipment_id`),
  KEY `cart_item_equipment_idx` (`equipment_id`),
  CONSTRAINT `cart_item_cart_fk` FOREIGN KEY (`cart_id`) REFERENCES `cart` (`cart_id`),
  CONSTRAINT `cart_item_equipment_fk` FOREIGN KEY (`equipment_id`) REFERENCES `rental_equipment` (`equipment_id`),
  CONSTRAINT `cart_item_date_order` CHECK ((`end_at` > `start_at`)),
  CONSTRAINT `cart_item_slot_aligned` CHECK (((minute(`start_at`) in (0,30)) and (second(`start_at`) = 0) and (minute(`end_at`) in (0,30)) and (second(`end_at`) = 0)))
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `customer`
--

DROP TABLE IF EXISTS `customer`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `customer` (
  `customer_id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(80) NOT NULL,
  `last_name` varchar(80) NOT NULL,
  PRIMARY KEY (`customer_id`),
  CONSTRAINT `customer_first_name_not_blank` CHECK ((trim(`first_name`) <> _utf8mb4'')),
  CONSTRAINT `customer_last_name_not_blank` CHECK ((trim(`last_name`) <> _utf8mb4''))
) ENGINE=InnoDB AUTO_INCREMENT=9002 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `defines_access`
--

DROP TABLE IF EXISTS `defines_access`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `defines_access` (
  `admin_id` int NOT NULL,
  `employee_id` int NOT NULL,
  PRIMARY KEY (`admin_id`,`employee_id`),
  KEY `access_employee_idx` (`employee_id`),
  CONSTRAINT `access_admin_fk` FOREIGN KEY (`admin_id`) REFERENCES `admin` (`admin_id`),
  CONSTRAINT `access_employee_fk` FOREIGN KEY (`employee_id`) REFERENCES `employee` (`employee_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `employee`
--

DROP TABLE IF EXISTS `employee`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee` (
  `employee_id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(80) NOT NULL,
  `last_name` varchar(80) NOT NULL,
  `manager_id` int NOT NULL,
  PRIMARY KEY (`employee_id`),
  KEY `employee_manager_idx` (`manager_id`),
  CONSTRAINT `employee_manager_fk` FOREIGN KEY (`manager_id`) REFERENCES `manager` (`manager_id`),
  CONSTRAINT `employee_first_name_not_blank` CHECK ((trim(`first_name`) <> _utf8mb4'')),
  CONSTRAINT `employee_last_name_not_blank` CHECK ((trim(`last_name`) <> _utf8mb4''))
) ENGINE=InnoDB AUTO_INCREMENT=9002 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Temporary view structure for view `employee_details`
--

DROP TABLE IF EXISTS `employee_details`;
/*!50001 DROP VIEW IF EXISTS `employee_details`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `employee_details` AS SELECT 
 1 AS `employee_id`,
 1 AS `first_name`,
 1 AS `last_name`,
 1 AS `email`,
 1 AS `manager_id`,
 1 AS `manager`,
 1 AS `business_id`,
 1 AS `business_name`*/;
SET character_set_client = @saved_cs_client;

--
-- Table structure for table `manager`
--

DROP TABLE IF EXISTS `manager`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `manager` (
  `manager_id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(80) NOT NULL,
  `last_name` varchar(80) NOT NULL,
  `business_id` int NOT NULL,
  PRIMARY KEY (`manager_id`),
  KEY `manager_business_idx` (`business_id`),
  CONSTRAINT `manager_business_fk` FOREIGN KEY (`business_id`) REFERENCES `business` (`business_id`),
  CONSTRAINT `manager_first_name_not_blank` CHECK ((trim(`first_name`) <> _utf8mb4'')),
  CONSTRAINT `manager_last_name_not_blank` CHECK ((trim(`last_name`) <> _utf8mb4''))
) ENGINE=InnoDB AUTO_INCREMENT=9002 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `payment`
--

DROP TABLE IF EXISTS `payment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payment` (
  `payment_id` int NOT NULL AUTO_INCREMENT,
  `amount` decimal(10,2) NOT NULL,
  `payment_date` datetime NOT NULL,
  `card_last4` char(4) NOT NULL,
  PRIMARY KEY (`payment_id`),
  CONSTRAINT `payment_amount_positive` CHECK ((`amount` > 0)),
  CONSTRAINT `payment_card_last4_digits` CHECK (regexp_like(`card_last4`,_utf8mb4'^[0-9]{4}$'))
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `rental_equipment`
--

DROP TABLE IF EXISTS `rental_equipment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `rental_equipment` (
  `equipment_id` int NOT NULL AUTO_INCREMENT,
  `equipment_type` varchar(60) NOT NULL,
  `description` varchar(255) NOT NULL,
  `rate` decimal(10,2) NOT NULL,
  `rate_unit` varchar(10) NOT NULL,
  `image_url` varchar(255) NOT NULL DEFAULT 'img/placeholder.jpg',
  `status` varchar(20) NOT NULL,
  `business_id` int NOT NULL,
  PRIMARY KEY (`equipment_id`),
  KEY `equipment_business_idx` (`business_id`),
  CONSTRAINT `equipment_business_fk` FOREIGN KEY (`business_id`) REFERENCES `business` (`business_id`),
  CONSTRAINT `equipment_description_not_blank` CHECK ((trim(`description`) <> _utf8mb4'')),
  CONSTRAINT `equipment_rate_positive` CHECK ((`rate` > 0)),
  CONSTRAINT `equipment_rate_unit_valid` CHECK ((`rate_unit` in (_utf8mb4'HOUR',_utf8mb4'DAY'))),
  CONSTRAINT `equipment_status_valid` CHECK ((`status` in (_utf8mb4'AVAILABLE',_utf8mb4'MAINTENANCE',_utf8mb4'RETIRED'))),
  CONSTRAINT `equipment_type_not_blank` CHECK ((trim(`equipment_type`) <> _utf8mb4''))
) ENGINE=InnoDB AUTO_INCREMENT=9002 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `reservation`
--

DROP TABLE IF EXISTS `reservation`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reservation` (
  `reservation_id` int NOT NULL AUTO_INCREMENT,
  `equipment_id` int NOT NULL,
  `customer_id` int NOT NULL,
  `payment_id` int DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `checkout_date` datetime NOT NULL,
  `due_date` datetime NOT NULL,
  PRIMARY KEY (`reservation_id`),
  KEY `reservation_equipment_idx` (`equipment_id`),
  KEY `reservation_customer_idx` (`customer_id`),
  KEY `reservation_payment_idx` (`payment_id`),
  CONSTRAINT `reservation_customer_fk` FOREIGN KEY (`customer_id`) REFERENCES `customer` (`customer_id`),
  CONSTRAINT `reservation_equipment_fk` FOREIGN KEY (`equipment_id`) REFERENCES `rental_equipment` (`equipment_id`),
  CONSTRAINT `reservation_payment_fk` FOREIGN KEY (`payment_id`) REFERENCES `payment` (`payment_id`),
  CONSTRAINT `reservation_date_order` CHECK ((`due_date` > `checkout_date`)),
  CONSTRAINT `reservation_slot_aligned` CHECK (((minute(`checkout_date`) in (0,30)) and (second(`checkout_date`) = 0) and (minute(`due_date`) in (0,30)) and (second(`due_date`) = 0))),
  CONSTRAINT `reservation_status_valid` CHECK ((`status` in (_utf8mb4'RESERVED',_utf8mb4'RETURNED',_utf8mb4'CANCELLED')))
) ENGINE=InnoDB AUTO_INCREMENT=9002 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `reservation_validate_insert` BEFORE INSERT ON `reservation` FOR EACH ROW BEGIN
    CALL validate_reservation(NEW.reservation_id, NEW.equipment_id, NEW.status, NEW.checkout_date, NEW.due_date);
END */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `reservation_validate_update` BEFORE UPDATE ON `reservation` FOR EACH ROW BEGIN
    IF NOT (NEW.equipment_id <=> OLD.equipment_id
            AND NEW.status <=> OLD.status
            AND NEW.checkout_date <=> OLD.checkout_date
            AND NEW.due_date <=> OLD.due_date) THEN
        CALL validate_reservation(NEW.reservation_id, NEW.equipment_id, NEW.status, NEW.checkout_date, NEW.due_date);
    END IF;
END */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;

--
-- Temporary view structure for view `reservation_details`
--

DROP TABLE IF EXISTS `reservation_details`;
/*!50001 DROP VIEW IF EXISTS `reservation_details`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `reservation_details` AS SELECT 
 1 AS `reservation_id`,
 1 AS `customer`,
 1 AS `equipment_id`,
 1 AS `equipment_type`,
 1 AS `business_name`,
 1 AS `status`,
 1 AS `checkout_date`,
 1 AS `due_date`,
 1 AS `payment_id`,
 1 AS `payment_amount`*/;
SET character_set_client = @saved_cs_client;

--
-- Dumping routines for database 'group9_pristine_final_20261129'
--
/*!50003 DROP PROCEDURE IF EXISTS `validate_reservation` */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
CREATE DEFINER=`root`@`localhost` PROCEDURE `validate_reservation`(
    IN p_reservation_id INT,
    IN p_equipment_id INT,
    IN p_status VARCHAR(20),
    IN p_start DATETIME,
    IN p_end DATETIME
)
BEGIN
    DECLARE v_equipment_status VARCHAR(20) DEFAULT NULL;
    DECLARE v_rate_unit VARCHAR(10) DEFAULT NULL;
    DECLARE v_conflicts INT DEFAULT 0;

    IF p_status = 'RESERVED' AND p_end > p_start THEN
        SELECT status, rate_unit INTO v_equipment_status, v_rate_unit
        FROM rental_equipment
        WHERE equipment_id = p_equipment_id
        FOR UPDATE;

        IF v_equipment_status IS NOT NULL THEN
            IF v_equipment_status <> 'AVAILABLE' THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Reservation rejected: the equipment is not available.';
            END IF;

            IF v_rate_unit = 'DAY' AND MOD(TIMESTAMPDIFF(MINUTE, p_start, p_end), 1440) <> 0 THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Reservation rejected: day-rate equipment must be rented in whole 24-hour days.';
            END IF;

            SELECT COUNT(*) INTO v_conflicts
            FROM reservation
            WHERE equipment_id = p_equipment_id
              AND status = 'RESERVED'
              AND reservation_id <> COALESCE(p_reservation_id, 0)
              AND checkout_date < p_end
              AND due_date > p_start
            FOR SHARE;

            IF v_conflicts > 0 THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Reservation rejected: the equipment is already reserved for part of that time.';
            END IF;
        END IF;
    END IF;
END ;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;

--
-- Final view structure for view `employee_details`
--

/*!50001 DROP VIEW IF EXISTS `employee_details`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`root`@`localhost` SQL SECURITY DEFINER */
/*!50001 VIEW `employee_details` AS select `e`.`employee_id` AS `employee_id`,`e`.`first_name` AS `first_name`,`e`.`last_name` AS `last_name`,`a`.`email` AS `email`,`m`.`manager_id` AS `manager_id`,concat(`m`.`first_name`,' ',`m`.`last_name`) AS `manager`,`b`.`business_id` AS `business_id`,`b`.`business_name` AS `business_name` from (((`employee` `e` left join `auth_account` `a` on((`a`.`employee_id` = `e`.`employee_id`))) join `manager` `m` on((`m`.`manager_id` = `e`.`manager_id`))) join `business` `b` on((`b`.`business_id` = `m`.`business_id`))) */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;

--
-- Final view structure for view `reservation_details`
--

/*!50001 DROP VIEW IF EXISTS `reservation_details`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`root`@`localhost` SQL SECURITY DEFINER */
/*!50001 VIEW `reservation_details` AS select `r`.`reservation_id` AS `reservation_id`,concat(`c`.`first_name`,' ',`c`.`last_name`) AS `customer`,`e`.`equipment_id` AS `equipment_id`,`e`.`equipment_type` AS `equipment_type`,`b`.`business_name` AS `business_name`,`r`.`status` AS `status`,`r`.`checkout_date` AS `checkout_date`,`r`.`due_date` AS `due_date`,`r`.`payment_id` AS `payment_id`,`p`.`amount` AS `payment_amount` from ((((`reservation` `r` join `customer` `c` on((`c`.`customer_id` = `r`.`customer_id`))) join `rental_equipment` `e` on((`e`.`equipment_id` = `r`.`equipment_id`))) join `business` `b` on((`b`.`business_id` = `e`.`business_id`))) left join `payment` `p` on((`p`.`payment_id` = `r`.`payment_id`))) */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-11-29 16:30:07
