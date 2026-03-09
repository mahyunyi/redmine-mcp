# Redmine Wiki Index — version9 Project

Project URL: `https://tasks.dxloo.com/projects/version9/wiki/`

Total pages: **453** (including sub-pages). This document summarizes the top-level pages organized by the wiki's own section structure.

---

## Wiki Main Page (`Wiki`)

The root page organizes all content into these sections: Redmine, Rules and requirements, Specifications, Programs/Software, Trainings, and 3rd Party.

---

## Redmine (Process & Issue Management)

| Page | Summary |
|---|---|
| `How_to_create_new_Issue_(BugFeaturePatch)` | Instructions for creating issues in Redmine |
| `New_Issue_for_Designers_-_what_information_to_include` | Guidelines for design-related issues |
| `Workflow` | Issue priorities (911/Urgent/High/Normal/Low), feature & bug workflow diagrams, estimate workflow, hotfix workflow, status definitions (Issue Review, Technical Review, Estimation, Backlog, etc.) |
| `Testers_and_Programmers_Collaboration_+_FeatureBug_rules` | Collaboration rules between testers and programmers |
| `Issue_TAGs_reference` | Reference for issue tags used in Redmine |
| `Adding_tasks_in_a_release_that_has_been_updated_on_test_servers` | Process for adding tasks to in-progress releases |
| `Definition_of_Ready_Checklist_(with_examples)` | Checklist for when an issue is ready for development |
| `ISSUE_LIFE-CYCLE` | Priority-based SLA table: Bug 911 = 24h, Feature 911 = 48h, etc. |
| `Issues_Workflow` | R&D department workflow: issue flow from Senior Manager through Director of R&D, Teamlead estimation, distribution |
| `Creating_Concise_and_Effective_Issue_Titles` | Guidelines for writing issue titles |
| `A_Comprehensive_Guide_to_Creating_and_Issue_in_Redmine` | Detailed guide for Redmine issue creation |

---

## Rules & Requirements (Development Standards)

| Page | Summary |
|---|---|
| `Code_Standards` | Index page linking to: Coding Style and Formatting, Way to use code structures, Dangerous code, PHP rules (PSR-1/PSR-2), HTML/CSS/JS rules, DB rules, Mobile app workflow |
| `Code_Specifications` | DMS Ajax endpoints, DWS Helpers (Url), Crons (DownloadImages), Tests (video tutorials) |
| `Setting_for_local_environment` | Local dev setup: virtual localhost, workstation config, repository/IDE setup, migrations, v9 software stack |
| `Git_and_Deployments` | Generic git info, hotfixes, staging sites (v1 and v2), live server update workflow. Links to old articles on deploy/subversion rules |
| `GIT` | Basic Git tutorial: installation, creating repos, common commands (for onboarding) |
| `Release_and_Deployment_Process_(PHP_7__PHP_8)` | Current release process: planning, implementing, deploying to DEV, testing, deploying to PROD. Merge rules: squash-and-merge to dev, merge-commit to master. PHP 8 migration branch info |
| `Release_and_Deployment_Process_(SAAXLOO)` | South Africa-specific release/deployment process |
| `Rules_and_requirements_for_databases` | DB naming conventions: foreign key constraint names (`SlaveTable__ForeignKeyField__MasterTable__PrimaryKeyField`), trigger names (`table_name__after_update`) |
| `Stages_of_rebase_release_onto_dev_in_Git_(Version_9)` | Old article on rebasing release branches |
| `Workflow_about_Live_servers_update_(Version_9)` | Process for updating live servers |

---

## Specifications — API

| Page | Summary |
|---|---|
| `API_-_overall_specification` | XLOO API overview: OAuth2 auth, rate limiting, response codes. REST API v1 endpoints (`/api/{mod}/{met}`): user, vehicle, lookups modules. JSON/XML response formats |
| `API_for_external_apps` | Full endpoint listing for external app API: GraphQL (`/api/graphql`), user auth, vehicle CRUD, image/video upload, lookups, VIN decode, VCR, settings, LVS streaming. ~60+ endpoints |
| `API_for_CSI` | CSI API: AuthHello (signup), AuthLogin, AuthLogout, AddVin, AuthData, AuthVinGet, AuthUpload |
| `API_for_SimCasts` | SimCasts mobile API: readbatch, readetag, getparams, syncauctiondata, getexpiringauctionlist, getfreechannels, setparams, setstatus, setfirebasetoken, setmessagestatus |
| `API_for_Simulcast` | Older Simulcast mobile API: get-free-channels (GET), set-params (POST) |
| `API_for_360VIR` | 360VIR API: Postman collection and OpenAPI YAML spec attached. Endpoint at 360view.wxloo.com:8084 |
| `AUTOXLOO_External_API_Documentation` | External API docs (attached .doc file, v1.1) |
| `Apigraphql` | Parent page for GraphQL sub-pages: _AutoIMS_AutoGrade_, _PaintTimeTemplate_, _Site, _Settings_, _vehicleMutation_, _Vendors_By_Vehicles_Id, _Vir, _VirRuleGroupMutation_, _VirRuleGroups_ |

---

## Specifications — Auctions, VIR & Simulcast

| Page | Summary |
|---|---|
| `Auctions_and_VIR` | Hub page for auction-related docs. Sub-pages: TOP GUNN Auction Link, OVE/Adesa/SmartAuction contacts, OVE Messages, AutoGrade info, Required info to setup Auctions, EVOX info, ART files, Acertus info, CAMS 2.1/XML/MPS info, AMS backups for reports, Auction Link customers/live/rules, VIR related info, OVE Schedule, VIRSlingshot iOS, Marketplace Billing. Many attached spec docs (OVE CSV/XML specs, SmartAuction specs, ADESA specs) |
| `Simulcast` | Simulcast overview: architecture (Events > Lanes > RunLists), roles (Online/Floor Buyers/Sellers, Block Clerk). Working schema: AMS import > Event Manager > Lanes/Events/RunLists > Buyer/Seller registration > Proxy bids > Clerk management > Floor monitor > AMS notification. Attached diagrams: bidding cycle, simulcast lifecycle |
| `Auction_Services` | Index: Administration, Vehicle Inspection |
| `Sale_Check_Out` | Empty/stub page for Sale Check Out feature |
| `How_to_restart_Simulcast_containers` | Lane Container Management instructions: access module, view Docker container status, refresh, restart containers, check event logs |
| `How_to_setup_reports` | Report setup instructions (attached .docx document) |
| `Reports_(Norwalk_AMS_etc)` | Reports overview: AMS report types (MarketReport, PostSaleResults, TitleStatus, PowerSearch, MyInventory, NoSaleListings, etc.) with cron URLs. Source CSV file info: separator=comma, delimiter=single quote, filename=`sales_{ams_auction_id}.csv` |
| `VIR_Openlane_and_OVE_Connectivity_(API)` | VIR external auction API: interface tabs, impacted files (V9/VCR/ExternalAuction classes), ACL items |
| `Test_Cases` | Index: Simulcast Test Cases, Streams (Wowza) Test Cases |

---

## Specifications — Vehicle Data

| Page | Summary |
|---|---|
| `VIN_Decoding` | VIN decoder behavior: decoded fields (Year, Make, Model, Trim, Body Style, Doors, Fuel Type), body-style-to-doors mapping table, trim selection flow, test VIN codes. Uses Chrome online database via API microservice |
| `VIN_Encoding` | VIN generation: manufacturing year encoding table (1980-2039), country codes, generic VIN model (17 positions), how custom VINs are generated |
| `Generic_Vehicle_Options` | Reference table: ~200+ vehicle options with IDs (Air Conditioning=5, Alloy Wheels=19, etc.) |
| `Generic_Vehicle_Options_(South_America)` | South America-specific vehicle options |
| `Generic_Makes_and_Models` | Reference table: makes and models by country (USA, SA, etc.) with model counts |
| `Generic_Body_Styles` | Reference table: body styles by motorized type (Cars, Trucks, Boats, Aircraft, Agricultural Equipment, etc.) |
| `Generic_Body_Styles_(South_America)` | South America-specific body styles |
| `Generic_Motorized_Types` | Motorized type categories |
| `Trucking` | Motorized type IDs and trucking vehicle classes (reefer trailers, flatbed trucks, etc.) |
| `Trucking_(related_to_Sandhills-TruckPaper_API)` | TruckPaper/Sandhills API integration for trucking |
| `Fuel_Consumption_Database` | Fuel consumption reference data |
| `List_of_tables_contained_difference_for_old_and_new_VIR` | Database table differences between old and new VIR |

---

## Specifications — DMS Features

| Page | Summary |
|---|---|
| `Settings` | DMS Settings index: 3rd Party Integration, Batch User Processing, Dealership, Dynamic Menu, Email, My Profile, News, Review, Sites, Staffing Module, Users, Website |
| `Admin_` | Admin module index: Advanced Lookup Tool, Available Trims Manager, Branding, Buyers Guide, Call Tracking Summary, Cache Management, CL Posting Report, CRON Log, Dealers, Deploy Changes, Email Management, Event Log, Live Help, Look up, Park Domains, Print Template Settings, Promotional Items, Share Icons, Statistics, Stock Images, Test Case, Update SVN |
| `Inventory` | Inventory module index: Additional Inventory, Backup Inventory, Inventory Reports, My Inventory, Quick Import, Recycle Bin, Upload Wizard, Details page, EAW 2, TransUnion Report, Window Sticker, Warranty Sticker, Pinterest, MercadoLibre |
| `Customers` | Customer module index: CRM, Leads, Live Help, Testimonials |
| `Home_page` | DMS home page components: Quick Navigation, FAQ, Latest News, Advertisement, Dealer info area, Dashboard metrics, Website analytics (Piwik) |
| `Login_page_dms` | DMS login page (stub) |
| `Other_DMS` | Other DMS features, sitemap, Website & Audit |
| `Super_Search` | Super Search feature (stub/placeholder) |
| `Highest_Voted_-_Calculations` | Algorithm for vehicle voting/ranking: Wilson score interval calculation using GOOD/FAIR/POOR votes |
| `Address_Formats` | Address format specifications |
| `Errors_Warnings_System_messages_Buttons` | UI standards for errors, warnings, system messages, and buttons |
| `Website_Localization_State_Name_Display_Mode` | Localization settings for state name display |

---

## Specifications — Integrations & Exchange

| Page | Summary |
|---|---|
| `Exchange` | Data exchange hub: Aggregator, Backpage, Craigslist, DFI, eBay, Feeds, Google AdWords, Gumtree, Kijiji, Override Exchange Settings, Twitter Post |
| `Craigslist_-_setup_process` | Craigslist posting setup |
| `Craigslist_Bulk_Posting_Interface` | Bulk CL posting interface |
| `Craigslist_proxy_settings` | CL proxy configuration |
| `Craigslist_"title"_options_table` | CL title options reference |
| `SEO` | SEO packages: Basic (webmaster tools) vs Deluxe (titles, descriptions, keywords, content optimization, internal links, image alt/title, social media links, URL optimization) |

---

## Specifications — Communication & Services

| Page | Summary |
|---|---|
| `Email_Settings` | CRM email setup: Outgoing Mail Configuration (admin-only), Group Mail Accounts (org-wide), Personal Mail Accounts (per-user). Marked as NOT ACTUAL |
| `Call_Tracking` | Call Tracking index: Advanced Call Summary, Call Summary, Settings |
| `SMS` | SMS feature (attached SRS document) |
| `Lead_Generation_Services` | Lead Gen index: Billable Summary, Export, Summary of Calls, Summary of Emails |
| `Live_Help` | Live Help / chat feature |
| `Live_Video_Streaming_(LVS)_-_instruction` | LVS setup: enable site access, user access, lead email config, Android app setup, QR code scanning, streaming workflow |
| `Mobile_Services` | Mobile index: Compliance App, Quick Upload |
| `Merchant_Services` | Payment processing index: Merchant Settings, Payment, PayPal Manager |
| `Finance` | Finance index: Seriti, Signio |
| `Round_Robin_Leads_Distribution` | Lead distribution algorithm |
| `Whann_Tech_Group` | Whann Tech Group integration |

---

## Environments & Infrastructure

| Page | Summary |
|---|---|
| `Environments` | Full environment listing with URLs and server IPs. LIVE: ixloo.com (USA/SA/Demo), goxloo.com (Local Autos), itrucktrader.com (Trucks), carsforsale.co.za (SA), saxloo.com (Africa), utc2-xloo.com (Africa Simulcast), globalcarexchange.com (Marketplace), utc10-xloo.com (NZ), motorboxx.goxloo.com (ex-SA), yxloo.com (Simulcast V9). Also TEST and STAGE environments |
| `System_Requirements` | System requirements |
| `Installation_guide` | Installation guide |
| `Autoxloo_Custom_Management_System_Installation` | CMS installation guide |

---

## Programs / Software / Tools

| Page | Summary |
|---|---|
| `Android_emulator` | Android emulator setup |
| `Apps_used_to_create_wireframes_mockups_UI_concepts_prototypes` | Design tools reference |
| `CL_Tool_Changelog` / `CL_Tool_update_history` | Craigslist tool changelog |
| `DSL_rebooter_...` | DSL modem reboot utility |
| `Fiddler_+_Android__iOS` | Network debugging with Fiddler |
| `Geo_IP` | GeoIP lookup tool |
| `Logmein_(remote_access_to_PCs)` | Remote access tool |
| `Postman_Tutorial` | Postman API testing tutorial |
| `Script_to_deactivate_Google_in_DMS` | Script for deactivating Google integration |
| `Share_screen_on_Android` | Android screen sharing |
| `Testing_Tool_-_Autoxloo_SVT` / `Testing_Tool_-_introduction` | Autoxloo SVT testing tool |
| `US_Proxy` | US proxy setup |
| `WebDriver_Factory` | WebDriver setup for automated testing |
| `Maven_+_TestNG_Project` | Java test automation project |
| `Auto_Test_-_introduction` | Automated testing introduction |
| `Webcrawler_-_program_for_Truck_Paper` | TruckPaper web crawler |

---

## Training & Onboarding

| Page | Summary |
|---|---|
| `Videos_for_New_Employees` | Training videos index (includes AMS Videos sub-page) |
| `Videos_by_Bondarenko_E_for_New_Employees` | Training videos by specific employee |
| `How_it_works` | System overview video (GTM recording, Russian) |
| `How_We_check_Feeds` | Feed checking training |
| `Live_Client_Demo_scripts_and_instructions` | Demo scripts for client presentations |

---

## Site Management

| Page | Summary |
|---|---|
| `New_Site_-_setup_process` / `New_Site_-_setup_workflow` | New site setup process |
| `New_Site_-_Required_Information` | Information needed for new site setup |
| `Billing_-_Required_Information` | Billing setup requirements |
| `How_to_Setup_Root_User_accesses_for_new_website` | Root user access setup |
| `How_to_Request_Access_in_DMS` | DMS access request process |
| `How_to_add_subsitesdomains_to_STAGE_sites` | Adding subsites/domains to staging |
| `Site_-_deactivation_process` / `Site_Deactivation_process` | Site deactivation process |
| `How_to_create_emails` | Email account creation |
| `Procedure_for_deleting_emails` / `Procedure_of_deleting_emails_hosted_by_us` | Email deletion procedures |
| `Simple_Import_for_Dealers` | Simple vehicle data import for dealers |
| `How_to_request_a_new_FTP_for_feeds_exchange_from_Admin` | FTP setup for feed exchange |
| `Setting_up_Sale_Check_Out_page_-_Instructions` | Sale checkout page configuration |
| `Setting_up_Twilio_number_-_instruction` | Twilio phone number setup |
| `SA_Current_Dealers_lists` / `SA_Live_Dealers_sites` / `USA_Live_Dealers_sites` | Dealer site listings by region |

---

## Company & HR

| Page | Summary |
|---|---|
| `_Company_Rules` | Company policies: hours of work (9-6 M-F), work performance conduct, communication rules |
| `Autoxloo_Testimonial_Procedure_and_Questions` | Customer testimonial process |
| `Autoxloo_products_logo` | Product logos |
| `Company_logo_and_name` | Company branding |
| `Salary_formula_and_exchange_rate` | Salary calculation |
| `Office_phone_extensions` | Office phone directory |
| `Work_Communications` | Communication tools and rules |
| `Emails_follow_up_process` | Email follow-up procedures |
| `Managers_Follow_ups_and_Escalation_process` | Management escalation process |
| `Go_To_Meeting` / `Go_To_Meeting_with_any_Vendors_Customers_and_Agents` | Meeting tool usage |
| `Desk_Time_Application` | Time tracking app |
| `Internal_Forms` | Internal company forms |
| `Vocabulary` | Company/product terminology |

---

## Archived Pages (prefix: trash can emoji)

~20 pages marked as deprecated. Includes old CRM modules, mobile apps, Copart integration, HipChat rules, vacation requests, old workflow docs. These should not be referenced for current development.

---

## Sub-Page Hierarchy (Notable)

Some top-level pages serve as hubs with many sub-pages:

- **`Auctions_and_VIR`** — ~15 sub-pages on auction setup, AMS, OVE, CAMS 2.1, Acertus
- **`Settings`** — 12 sub-pages covering all DMS settings areas
- **`Admin_`** — 23 sub-pages covering admin features
- **`Inventory`** — 14 sub-pages covering inventory management features
- **`Exchange`** — 11 sub-pages covering data exchange integrations
- **`API_for_external_apps`** — 60+ linked endpoint documentation pages
- **`Apigraphql`** — GraphQL schema pages (_Site, _Settings_, _Vir, mutations, etc.)
- **`Simulcast`** — 13 sub-pages describing the full simulcast workflow steps
