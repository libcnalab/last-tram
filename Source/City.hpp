// Written by Tools/make.py from Tools/kit/city.py: the measures of Port Merrow. Do not change it here.
#pragma once

namespace City
{
    inline constexpr int kColumns = 19, kRows = 6;
    /** @brief What leads east from each crossing, street by street from the north: - a street, B a bridge, T the way under the river, a blank open water. */
    inline constexpr const char* kEast[] = {"-------B--- -------", "-------  --B---- --", "-------B--- -  ----", "------TTT--B-------", "-------B--- ----  -", "------- ---B- -----", "------- --- -------"};
    inline constexpr float kStepX = 91.680f, kStepZ = 71.200f, kRoad = 12.00f, kWalk = 4.00f, kKerb = 0.15f, kLane = 1.95f, kElDeck = 7.35f;
    /** @brief Where the middle of each street that runs north and south lies, from the west: the blocks between them are not all as wide. One more than there are columns. */
    inline constexpr float kStreetX[] = {0.000f, 91.680f, 183.360f, 275.040f, 366.720f, 458.400f, 550.080f, 641.760f, 733.440f, 825.120f, 916.800f, 1008.480f, 1100.160f, 1176.480f, 1283.520f, 1370.080f, 1466.880f, 1538.080f, 1650.240f, 1741.920f};
    /** @brief What stands in each block, row by row from the north: H homes, R tenements, S shops, D downtown, P park, C church, T theatre, L police, Y depot, B the Blue Heron, W warehouses, O the hospital, G the garage, V water. */
    inline constexpr const char* kLayout[] = {"HHPCHHRVDODVHHPHHRH", "HSPPSRRVDDDVRSSRHHP", "RSDDSSRVSDSVSDSRRHH", "STDLDSYVDDDVSRWWRSR", "RBSSSRWVSGSVRWWWWRR", "WWWWWWWVWWWVWWWWWWW"};
    /** @brief The wards of the town, and for each block, row by row from the north, the number of the one it is in. */
    inline constexpr const char* kQuarterNames[] = {"Old Town", "Downtown", "The Harbour", "The Island", "Ashgrove", "The Works"};
    inline constexpr const char* kQuarters[] = {"0000000033334444444", "0000000033334444444", "1111111133334444444", "1111111133335555555", "2222222233335555555", "2222222233335555555"};
    struct Place { const char* name; float x, z; };
    inline constexpr Place kPlaces[] = {
        {"Bridge0", 687.60f, 0.00f},
        {"Bridge1East", 1054.32f, 71.20f},
        {"Bridge2", 687.60f, 142.40f},
        {"Bridge3East", 1054.32f, 213.60f},
        {"Bridge4", 687.60f, 284.80f},
        {"Bridge5East", 1054.32f, 356.00f},
        {"StationOrpheumN", 176.02f, 277.25f},
        {"StationOrpheumS", 103.02f, 292.35f},
        {"StationUnionN", 267.70f, 134.85f},
        {"StationUnionS", 194.70f, 149.95f},
        {"TunnelEast", 817.12f, 213.60f},
        {"TunnelWest", 558.08f, 213.60f},
        {"church", 320.88f, 58.20f},
        {"depot", 574.08f, 249.20f},
        {"garage", 124.48f, 317.20f},
        {"garageVoss", 882.96f, 352.60f},
        {"gate", 175.36f, 319.89f},
        {"gunsmith", 874.80f, 292.80f},
        {"heron", 129.84f, 292.20f},
        {"hospital", 870.96f, 48.28f},
        {"orpheum", 137.52f, 277.30f},
        {"park", 229.20f, 47.60f},
        {"precinct", 320.88f, 273.80f},
        {"pumps", 504.24f, 74.60f},
        {"pumpsEast", 1327.78f, 208.23f},
        {"yard", 138.48f, 315.60f},
    };
    /** @brief The part of the town whose streets are bent: west, north, east, south; and how far they leave their lines. See Roads::bend. */
    inline constexpr float kBent[] = {1110.160f, 6.000f, 1733.920f, 421.200f}, kSway[] = {19.00f, 15.00f};
    inline constexpr float kTram[][2] = {{539.13f, 215.55f}, {540.69f, 215.69f}, {542.21f, 216.09f}, {543.63f, 216.76f}, {544.92f, 217.66f}, {546.02f, 218.76f}, {546.92f, 220.05f}, {547.59f, 221.47f}, {547.99f, 222.99f}, {548.13f, 224.55f}, {548.13f, 345.05f}, {547.99f, 346.61f}, {547.59f, 348.13f}, {546.92f, 349.55f}, {546.02f, 350.84f}, {544.92f, 351.94f}, {543.63f, 352.84f}, {542.21f, 353.51f}, {540.69f, 353.91f}, {539.13f, 354.05f}, {194.31f, 354.05f}, {192.75f, 353.91f}, {191.23f, 353.51f}, {189.81f, 352.84f}, {188.52f, 351.94f}, {187.42f, 350.84f}, {186.52f, 349.55f}, {185.85f, 348.13f}, {185.45f, 346.61f}, {185.31f, 345.05f}, {185.31f, 224.55f}, {185.45f, 222.99f}, {185.85f, 221.47f}, {186.52f, 220.05f}, {187.42f, 218.76f}, {188.52f, 217.66f}, {189.81f, 216.76f}, {191.23f, 216.09f}, {192.75f, 215.69f}, {194.31f, 215.55f}};
    inline constexpr float kEl[][2] = {{444.40f, 142.40f}, {446.59f, 142.57f}, {448.73f, 143.09f}, {450.76f, 143.93f}, {452.63f, 145.07f}, {454.30f, 146.50f}, {455.73f, 148.17f}, {456.87f, 150.04f}, {457.71f, 152.07f}, {458.23f, 154.21f}, {458.40f, 156.40f}, {458.40f, 270.80f}, {458.23f, 272.99f}, {457.71f, 275.13f}, {456.87f, 277.16f}, {455.73f, 279.03f}, {454.30f, 280.70f}, {452.63f, 282.13f}, {450.76f, 283.27f}, {448.73f, 284.11f}, {446.59f, 284.63f}, {444.40f, 284.80f}, {105.68f, 284.80f}, {103.49f, 284.63f}, {101.35f, 284.11f}, {99.32f, 283.27f}, {97.45f, 282.13f}, {95.78f, 280.70f}, {94.35f, 279.03f}, {93.21f, 277.16f}, {92.37f, 275.13f}, {91.85f, 272.99f}, {91.68f, 270.80f}, {91.68f, 156.40f}, {91.85f, 154.21f}, {92.37f, 152.07f}, {93.21f, 150.04f}, {94.35f, 148.17f}, {95.78f, 146.50f}, {97.45f, 145.07f}, {99.32f, 143.93f}, {101.35f, 143.09f}, {103.49f, 142.57f}, {105.68f, 142.40f}};
    /** @brief Where the streetcar stops. */
    inline constexpr float kTramStops[][2] = {{229.20f, 215.55f}, {412.56f, 215.55f}, {548.13f, 284.80f}, {504.24f, 354.05f}, {320.88f, 354.05f}, {185.31f, 284.80f}};
    /** @brief The middle of each station of the elevated. */
    inline constexpr float kElStops[][2] = {{231.20f, 142.40f}, {139.52f, 284.80f}};
    /** @brief The round of a boat: Merrow. */
    inline constexpr float kBoatMerrow[][2] = {{693.2f, 569.2f}, {693.2f, 557.2f}, {693.2f, 545.2f}, {693.2f, 533.2f}, {693.2f, 521.2f}, {693.2f, 509.2f}, {693.2f, 497.2f}, {693.2f, 485.2f}, {693.2f, 473.2f}, {693.2f, 461.2f}, {693.2f, 449.2f}, {693.2f, 437.2f}, {693.2f, 425.2f}, {693.2f, 413.2f}, {693.2f, 401.2f}, {693.2f, 389.2f}, {693.2f, 377.2f}, {693.2f, 365.2f}, {693.2f, 353.2f}, {693.2f, 341.2f}, {693.2f, 329.2f}, {693.2f, 317.2f}, {693.2f, 305.2f}, {693.2f, 293.2f}, {693.2f, 281.2f}, {693.2f, 269.2f}, {693.2f, 257.2f}, {693.2f, 245.2f}, {693.2f, 233.2f}, {693.2f, 221.2f}, {693.2f, 209.2f}, {693.2f, 197.2f}, {693.2f, 185.2f}, {693.2f, 173.2f}, {693.2f, 161.2f}, {693.2f, 149.2f}, {693.2f, 137.2f}, {693.2f, 125.2f}, {693.2f, 113.2f}, {693.2f, 101.2f}, {693.2f, 89.2f}, {693.2f, 77.2f}, {693.2f, 65.2f}, {693.2f, 53.2f}, {693.2f, 41.2f}, {693.2f, 29.2f}, {693.2f, 17.2f}, {693.2f, 5.2f}, {693.2f, -6.8f}, {693.2f, -18.8f}, {693.2f, -30.8f}, {693.2f, -38.0f}, {692.8f, -40.1f}, {691.6f, -42.0f}, {689.7f, -43.2f}, {687.6f, -43.6f}, {685.5f, -43.2f}, {683.6f, -42.0f}, {682.4f, -40.1f}, {682.0f, -38.0f}, {682.0f, -38.0f}, {682.0f, -26.0f}, {682.0f, -14.0f}, {682.0f, -2.0f}, {682.0f, 10.0f}, {682.0f, 22.0f}, {682.0f, 34.0f}, {682.0f, 46.0f}, {682.0f, 58.0f}, {682.0f, 70.0f}, {682.0f, 82.0f}, {682.0f, 94.0f}, {682.0f, 106.0f}, {682.0f, 118.0f}, {682.0f, 130.0f}, {682.0f, 142.0f}, {682.0f, 154.0f}, {682.0f, 166.0f}, {682.0f, 178.0f}, {682.0f, 190.0f}, {682.0f, 202.0f}, {682.0f, 214.0f}, {682.0f, 226.0f}, {682.0f, 238.0f}, {682.0f, 250.0f}, {682.0f, 262.0f}, {682.0f, 274.0f}, {682.0f, 286.0f}, {682.0f, 298.0f}, {682.0f, 310.0f}, {682.0f, 322.0f}, {682.0f, 334.0f}, {682.0f, 346.0f}, {682.0f, 358.0f}, {682.0f, 370.0f}, {682.0f, 382.0f}, {682.0f, 394.0f}, {682.0f, 406.0f}, {682.0f, 418.0f}, {682.0f, 430.0f}, {682.0f, 442.0f}, {682.0f, 454.0f}, {682.0f, 466.0f}, {682.0f, 478.0f}, {682.0f, 490.0f}, {682.0f, 502.0f}, {682.0f, 514.0f}, {682.0f, 526.0f}, {682.0f, 538.0f}, {682.0f, 550.0f}, {682.0f, 562.0f}, {682.0f, 569.2f}, {682.4f, 573.9f}, {683.6f, 577.9f}, {685.5f, 580.6f}, {687.6f, 581.5f}, {689.7f, 580.6f}, {691.6f, 577.9f}, {692.8f, 573.9f}, {693.2f, 569.2f}};
    /** @brief The round of a boat: Channel. */
    inline constexpr float kBoatChannel[][2] = {{1059.9f, 569.2f}, {1059.9f, 557.2f}, {1059.9f, 545.2f}, {1059.9f, 533.2f}, {1059.9f, 521.2f}, {1059.9f, 509.2f}, {1059.9f, 497.2f}, {1059.9f, 485.2f}, {1059.9f, 473.2f}, {1059.9f, 461.2f}, {1059.9f, 449.2f}, {1059.9f, 437.2f}, {1059.9f, 425.2f}, {1059.9f, 413.2f}, {1059.9f, 401.2f}, {1059.9f, 389.2f}, {1059.9f, 377.2f}, {1059.9f, 365.2f}, {1059.9f, 353.2f}, {1059.9f, 341.2f}, {1059.9f, 329.2f}, {1059.9f, 317.2f}, {1059.9f, 305.2f}, {1059.9f, 293.2f}, {1059.9f, 281.2f}, {1059.9f, 269.2f}, {1059.9f, 257.2f}, {1059.9f, 245.2f}, {1059.9f, 233.2f}, {1059.9f, 221.2f}, {1059.9f, 209.2f}, {1059.9f, 197.2f}, {1059.9f, 185.2f}, {1059.9f, 173.2f}, {1059.9f, 161.2f}, {1059.9f, 149.2f}, {1059.9f, 137.2f}, {1059.9f, 125.2f}, {1059.9f, 113.2f}, {1059.9f, 101.2f}, {1059.9f, 89.2f}, {1059.9f, 77.2f}, {1059.9f, 65.2f}, {1059.9f, 53.2f}, {1059.9f, 41.2f}, {1059.9f, 29.2f}, {1059.9f, 17.2f}, {1059.9f, 5.2f}, {1059.9f, -6.8f}, {1059.9f, -18.8f}, {1059.9f, -30.8f}, {1059.9f, -38.0f}, {1059.5f, -40.1f}, {1058.3f, -42.0f}, {1056.5f, -43.2f}, {1054.3f, -43.6f}, {1052.2f, -43.2f}, {1050.4f, -42.0f}, {1049.1f, -40.1f}, {1048.7f, -38.0f}, {1048.7f, -38.0f}, {1048.7f, -26.0f}, {1048.7f, -14.0f}, {1048.7f, -2.0f}, {1048.7f, 10.0f}, {1048.7f, 22.0f}, {1048.7f, 34.0f}, {1048.7f, 46.0f}, {1048.7f, 58.0f}, {1048.7f, 70.0f}, {1048.7f, 82.0f}, {1048.7f, 94.0f}, {1048.7f, 106.0f}, {1048.7f, 118.0f}, {1048.7f, 130.0f}, {1048.7f, 142.0f}, {1048.7f, 154.0f}, {1048.7f, 166.0f}, {1048.7f, 178.0f}, {1048.7f, 190.0f}, {1048.7f, 202.0f}, {1048.7f, 214.0f}, {1048.7f, 226.0f}, {1048.7f, 238.0f}, {1048.7f, 250.0f}, {1048.7f, 262.0f}, {1048.7f, 274.0f}, {1048.7f, 286.0f}, {1048.7f, 298.0f}, {1048.7f, 310.0f}, {1048.7f, 322.0f}, {1048.7f, 334.0f}, {1048.7f, 346.0f}, {1048.7f, 358.0f}, {1048.7f, 370.0f}, {1048.7f, 382.0f}, {1048.7f, 394.0f}, {1048.7f, 406.0f}, {1048.7f, 418.0f}, {1048.7f, 430.0f}, {1048.7f, 442.0f}, {1048.7f, 454.0f}, {1048.7f, 466.0f}, {1048.7f, 478.0f}, {1048.7f, 490.0f}, {1048.7f, 502.0f}, {1048.7f, 514.0f}, {1048.7f, 526.0f}, {1048.7f, 538.0f}, {1048.7f, 550.0f}, {1048.7f, 562.0f}, {1048.7f, 569.2f}, {1049.1f, 573.9f}, {1050.4f, 577.9f}, {1052.2f, 580.6f}, {1054.3f, 581.5f}, {1056.5f, 580.6f}, {1058.3f, 577.9f}, {1059.5f, 573.9f}, {1059.9f, 569.2f}};
    /** @brief The round of a boat: Lake. */
    inline constexpr float kBoatLake[][2] = {{1631.0f, 779.2f}, {1629.3f, 789.0f}, {1624.5f, 798.8f}, {1616.4f, 808.5f}, {1605.1f, 818.0f}, {1590.6f, 827.4f}, {1573.1f, 836.6f}, {1552.6f, 845.5f}, {1529.1f, 854.2f}, {1502.9f, 862.5f}, {1473.9f, 870.5f}, {1442.4f, 878.1f}, {1408.4f, 885.3f}, {1372.1f, 892.0f}, {1333.6f, 898.2f}, {1293.2f, 903.9f}, {1251.0f, 909.1f}, {1207.1f, 913.7f}, {1161.8f, 917.8f}, {1115.3f, 921.2f}, {1067.7f, 924.1f}, {1019.2f, 926.3f}, {970.2f, 927.9f}, {920.7f, 928.9f}, {871.0f, 929.2f}, {821.3f, 928.9f}, {771.8f, 927.9f}, {722.7f, 926.3f}, {674.3f, 924.1f}, {626.7f, 921.2f}, {580.1f, 917.8f}, {534.8f, 913.7f}, {491.0f, 909.1f}, {448.7f, 903.9f}, {408.3f, 898.2f}, {369.9f, 892.0f}, {333.6f, 885.3f}, {299.6f, 878.1f}, {268.0f, 870.5f}, {239.0f, 862.5f}, {212.8f, 854.2f}, {189.3f, 845.5f}, {168.8f, 836.6f}, {151.3f, 827.4f}, {136.9f, 818.0f}, {125.6f, 808.5f}, {117.5f, 798.8f}, {112.6f, 789.0f}, {111.0f, 779.2f}, {112.6f, 769.4f}, {117.5f, 759.6f}, {125.6f, 749.9f}, {136.9f, 740.4f}, {151.3f, 731.0f}, {168.8f, 721.8f}, {189.3f, 712.9f}, {212.8f, 704.2f}, {239.0f, 695.9f}, {268.0f, 687.9f}, {299.6f, 680.3f}, {333.6f, 673.1f}, {369.9f, 666.4f}, {408.3f, 660.2f}, {448.7f, 654.5f}, {491.0f, 649.3f}, {534.8f, 644.7f}, {580.1f, 640.6f}, {626.7f, 637.2f}, {674.3f, 634.3f}, {722.7f, 632.1f}, {771.8f, 630.5f}, {821.3f, 629.5f}, {871.0f, 629.2f}, {920.7f, 629.5f}, {970.2f, 630.5f}, {1019.2f, 632.1f}, {1067.7f, 634.3f}, {1115.3f, 637.2f}, {1161.8f, 640.6f}, {1207.1f, 644.7f}, {1251.0f, 649.3f}, {1293.2f, 654.5f}, {1333.6f, 660.2f}, {1372.1f, 666.4f}, {1408.4f, 673.1f}, {1442.4f, 680.3f}, {1473.9f, 687.9f}, {1502.9f, 695.9f}, {1529.1f, 704.2f}, {1552.6f, 712.9f}, {1573.1f, 721.8f}, {1590.6f, 731.0f}, {1605.1f, 740.4f}, {1616.4f, 749.9f}, {1624.5f, 759.6f}, {1629.3f, 769.4f}};
    inline constexpr float kWater = -0.55f;  ///< How high the river and the lake stand.
    /** @brief What the map of the game shows, in metres of the town; and how large it lies on the window. */
    inline constexpr float kMapWest = -40.0f, kMapNorth = -58.0f, kMapEast = 1781.9f, kMapSouth = 663.2f, kMapWide = 1200.0f, kMapHigh = 475.0f;
    /** @brief The same of the sheet of the country north of the town; and where the town ends. */
    inline constexpr float kRegionWest = -153.0f, kRegionNorth = -2060.0f, kRegionEast = 1895.0f, kRegionSouth = 138.0f, kRegionWide = 596.3f, kRegionHigh = 640.0f, kNorth = -12.0f;
}

namespace Stock
{
    /** @brief The material of a car that has burnt out. */
    inline constexpr const char* kBurnt = "a27400d8-dd73-55fb-848a-c0ad010992a7";
    /** @brief The glass of a car that a shot has gone through. */
    inline constexpr const char* kShattered = "95f0abaa-7a06-5c42-8275-fb354399417c";
    /** @brief The glass of a car for whoever looks out through it; and what one sees of oneself then: two arms. */
    inline constexpr const char* kPane = "598a212d-320c-54b8-9fc6-d1f28ccb7d6f";
    inline constexpr const char* kArms = "f394e5da-d285-5821-926c-48c1f9e565f8";
    /** @brief A model of car: the prefabs it comes as, by colour, and how it goes. */
    struct CarModel { const char* name; const char* prefabs[6]; float topSpeed, length; const char* says; };
    inline constexpr CarModel kCars[] = {
        {"Marlow", {"6bfd31d0-eaa6-5b79-be98-db4fff5df875", "82e0d3e0-64c8-5275-a287-b85495cc2561", "9adab399-0a25-5dfe-9d3d-bb59ceb209b6", "d805968c-1606-5251-9744-26be2b57c3c7", "d8c36dba-6b42-5a60-a12b-8bcd668e2d2c"}, 29.0f, 3.94f, "Marlow Six, 1929. Four doors, forty horses, and nothing to be ashamed of."},
        {"Lark", {"f5fd3f43-20ad-5c1d-be36-c6300a27f8d1", "accfd6f1-3972-53db-98a1-8946b1bef9a8", "40a6ff97-248e-59c8-921e-c5bb3cd8103f"}, 32.0f, 3.75f, "Lark Coupe, 1930. Light on its feet, and the rumble seat is a promise."},
        {"Comet", {"5e07ca2b-39e8-5e62-b32c-0977613616d1", "6b2ec741-be71-5b3c-b3c7-04e8be23fdb0"}, 40.0f, 4.19f, "Comet Speedster, 1931. Built for Shore Road on a Sunday."},
        {"Regent", {"149ee5f0-d35f-5875-b9dd-4015d913ce6a", "8724c95b-ebe2-5ea2-b4fe-071c6122c47a", "50d487bc-e437-55f2-9009-f42f82c82e1f"}, 35.0f, 4.56f, "Regent Eight, 1931. A drawing room that does seventy."},
        {"Delmar", {"fde756d4-3491-574b-a909-5c5bf9dc540c", "2479db4a-67a8-5194-b792-d66c3c092a54", "f091589e-2be0-594a-8d94-bce9bb42f0f6"}, 24.0f, 3.63f, "Delmar Model D, 1926. Half the town learned to drive in one, and it has forgiven them."},
        {"Sovereign", {"235279b3-3091-5edb-9d8c-0082f79840b7", "77f01c4c-4ba9-5e8e-a4a2-c6bf847a6aec", "59d583c1-e327-5964-bd2b-0d4acbbfb398"}, 36.0f, 5.03f, "Sovereign Twelve, 1930. Seven seats, a glass behind the driver, and a bill to match."},
        {"Wren", {"17cf3bf3-534b-5a0a-ba47-16dd56c13b6d", "6021d0c6-0196-5ac8-adad-78da8a366833", "b14b5d6a-a314-554b-aba8-b2ef842d7d9c"}, 31.0f, 3.52f, "Wren Runabout, 1928. Two seats, one door that works, all the fun there is for the money."},
        {"Baron", {"88eb5c49-a0c8-5ae5-9dd2-3ad46b2e10dc", "6b941ce6-b196-5e72-aa0f-d450363d18db", "85b9686d-7cae-5f87-b718-7503387969b0"}, 38.0f, 4.06f, "Baron Sport Coupe, 1931. A long bonnet with a short excuse behind it."},
        {"Harrow", {"feb03c28-071e-5331-bfbd-62105fd71cd6", "2053c4ff-a136-508c-b3b0-0c9b71d58776", "cec30348-e076-58ba-82dd-ccb66a8e139c"}, 30.0f, 4.35f, "Harrow Tourer, 1929. Four seats and no roof, for those who trust the weather of the lake."},
        {"Calder", {"b836801a-f6f5-5084-88d7-2b5dec148420", "8707e49e-c703-5f24-81df-aed156059719", "db94f6cf-9443-5185-948c-f20a935eaef2"}, 32.0f, 4.29f, "Calder Eight, 1931. What a bank manager drives, and a bank robber after him."},
        {"Tolland", {"7fc41558-da78-5255-9d38-c48a5bae1dbe", "e82cc355-b63f-5720-9979-d088377c476c", "6cfeff80-f724-53d4-80b1-9e73b88a97c9"}, 25.0f, 4.30f, "Tolland half-ton pick-up. Every farm north of the town has one, and a dog in the back of it."},
        {"Ardent", {"af315bac-7781-55a1-8fa5-55ae9a86f267", "2de41900-e864-5cdd-8415-4e260369a740"}, 52.0f, 4.12f, "Ardent Streamline, 1931. Three were built. It does a hundred and fifteen, and it looks it standing still."},
        {"Vandal", {"8215544a-9230-5baa-a77b-292535b4f095", "70196385-4236-5117-a29e-16c3abfafa7a"}, 48.0f, 3.56f, "The Vandal. A Wren with an engine out of something much larger, by a mechanic who should have known better."},
        {"Brannock", {"bddbd4bf-4352-5188-aa00-86d50c3d9432", "ab2607a3-aa56-5c43-b807-8f35d3c5308e"}, 62.0f, 4.04f, "Brannock Special. It won on Shore Road in 1930 and has not been allowed back. A hundred and forty miles an hour."},
        {"Cab", {"af3c15aa-607c-5181-ae6a-e4ce32f8259a"}, 29.0f, 3.94f, "A cab of the Merrow Cab Company. It knows every street and will not be hurried."},
        {"Patrol", {"5f22d379-84eb-5084-96ea-75ceddbf24ee"}, 34.0f, 3.94f, "Patrol car of the 9th Precinct. Faster than it looks."},
        {"Pursuit", {"4608870a-2401-5c94-8e24-4ac561131090"}, 43.0f, 4.51f, "Pursuit car of the 9th Precinct, 1931. Eight cylinders, bought after too many Regents got away."},
        {"Trooper", {"d1c6579a-7269-5190-b93b-3c318a8f6cfa"}, 47.0f, 4.96f, "Highway patrol car of the county. Twelve cylinders, for Shore Road and whoever races on it."},
        {"Hauler", {"0f5129e5-94d3-54a4-b6ca-b5f669611bcc", "06175a69-3102-57e1-b32d-5c39c7900709", "7d7a6da3-7125-5918-b818-35f1d5a0f27b"}, 21.0f, 5.20f, "Hauler one-and-a-half ton lorry. It carries anything, slowly."},
        {"Parcel", {"31cca95d-bd4f-5ec8-b595-744ad71debbe", "71e9dcb1-f4d3-5ec0-b47b-ab68b82663a2"}, 23.0f, 4.60f, "Parcel delivery van. Bread in the morning, something else at night."},
    };
    struct Figure { const char* name; const char* prefab; };
    inline constexpr Figure kPeople[] = {
        {"Emil", "b9811fda-87cb-5943-a119-9eab32d51746"},
        {"Marchetti", "1b30f682-b460-5ae1-b650-90ed609090f6"},
        {"Nico", "ec68e38f-7042-5803-b442-294e0114e041"},
        {"Leo", "e8760126-2a59-5cee-a8e3-01cddd0a63b9"},
        {"Silas", "1c3d44c5-6336-56b3-b782-09b05df3fa2f"},
        {"Hobbs", "ebf43170-1391-5173-b970-ca4c5fdf617c"},
        {"Petey", "852c8c6b-f695-5206-b715-5c8ddb1ac5cb"},
        {"Clara", "37b2a4c8-cc97-5e81-9c3e-79547a7d265f"},
        {"Rourke", "6f74eeb7-91ba-53e4-9dd2-92603c03e6f6"},
        {"Pike", "fa8ffc5f-8b1b-5956-93f2-aae169036871"},
        {"Ada", "78fabb6b-455e-55fd-925f-0638109c0357"},
        {"Gunman1", "6c66313f-828a-5f24-b31d-e97ba6757957"},
        {"Gunman2", "ad3e181a-8b4a-5c80-b616-7db139ae4490"},
        {"Gunman3", "6df5b3dd-e89c-5d37-9abf-f60c41c430ea"},
        {"Cop1", "258f78c6-b10e-5ce8-992f-bed7c4901138"},
        {"Cop2", "a65067c7-a412-53f3-9415-f1f1d578e867"},
        {"Man1", "69794374-8e57-5a1b-869a-4e1a7040f7ae"},
        {"Man2", "f4365f10-8298-5414-9cdc-248fb6ded033"},
        {"Man3", "206176b7-6ffa-51d9-9227-d5b98d5bc898"},
        {"Man4", "d8e1b916-6cb2-5989-b616-e5d02f27f5bd"},
        {"Man5", "6205cdfe-bb2e-52d2-8fcf-895f02a8b6f0"},
        {"Man6", "3c5e2047-93a7-5234-9659-a755302b43a6"},
        {"Lady1", "31f6e045-915d-567e-9833-d2bcdbbabe04"},
        {"Lady2", "603e1a6d-c552-5e62-9ea3-3409f7b65a4d"},
        {"Lady3", "22a1e5ef-6d5a-508f-80aa-adc4911dfbc1"},
        {"Lady4", "50834d0a-6f3d-56e3-9211-522c38248f25"},
        {"Nurse", "b1e36a67-2cb6-5473-9e92-123ab0245ed8"},
    };
}

namespace Talk
{
    /** @brief What people in the street say when one speaks to them, and what one says first. Each is a sound of the scene too: "Chat T3". */
    inline constexpr const char* kHello[] = {"Excuse me.", "Good day to you.", "A word, if you have a moment.", "Pardon me."};
    inline constexpr const char* kTown[] = {"Morning.", "Have you a light? No? Never mind.", "Mind the streetcar. It does not mind you.", "Forty cents an hour, and glad of it, the way things are.", "If it is a doctor you want, Saint Bride's is on the island, at the north end.", "Voss on Quay Street mends anything with wheels. He is on the island, by the water.", "Harlow sells a gun to anybody with the money. On the island, round the back of Voss's.", "Petrol? There are pumps on Chapel Street, and more at the garage on the island.", "Market Street goes under the river now. Since twenty-seven. I still take the bridge.", "Keep under forty past the Ninth Precinct, mister. They have a new car.", "They say the Blue Heron serves more than coffee. I would not know.", "Those men in the long cars are best let alone. You did not hear that from me.", "The boats? Coal for the gas works, mostly. Up the river and down again.", "It will rain on the lake by evening. It always does.", "I have nothing to say to you.", "Do I know you? I think not.", "The elevated is quicker, if you can bear the stairs.", "Shore Road on a Sunday, that is the place to be. If you have a car that goes.", "A cab? Drive one yourself. There is always somebody who wants to be somewhere else.", "My brother went out to Loon Corners. He says the air is free there, and nothing else is."};
    inline constexpr const char* kLaw[] = {"Move along.", "Keep it under forty, and we shall get on.", "I have my eye on you.", "Nothing to see here.", "If you have lost something, the precinct is on Market Street.", "A quiet night is all I ask."};
    inline constexpr const char* kMob[] = {"Walk on, friend.", "You did not see us.", "It is a fine evening. Do not spoil it.", "You are in my light.", "Ask at the Heron. Or better, do not ask."};
    inline constexpr const char* kOwner[] = {"Hey! That is my car!", "Oh no, you do not!", "Get your hands off my car!", "Stop, thief! Stop him!", "All right! Take it! Take it!", "Do not shoot! It is only a car.", "Enough! I have had enough.", "And stay out of it!", "Find yourself another one!", "I shall remember your face, mister!"};
    inline constexpr const char* kAsk[] = {"Where would I find a doctor?", "Who mends a car about here?", "Where does a man buy a gun?", "Where do I get petrol?"};
    inline constexpr const char* kWay[] = {"Saint Bride's, on the island, at the north end. They mend you first and ask afterwards.", "You want Voss, on Quay Street, on the island. He mends anything with wheels.", "Not from me, you did not hear it. Harlow's, on the island, round the back of Voss's.", "The nearest pumps? That way. You cannot miss them."};
    inline constexpr const char* kBeat[] = {"Saint Bride's, on the island. Walk in, if you can walk.", "Voss, on Quay Street. Tell him to look at your brakes as well.", "I shall forget you asked me that. Once.", "The pumps are that way. Pay before you drive off."};
    inline constexpr const char* kCoat[] = {"Saint Bride's. You may need it sooner than you think.", "Voss, on the island. He does not talk, and nor do you.", "Harlow, behind the garage on the island. Bring money and no names.", "Do I look like a signpost? That way."};
    inline constexpr const char* kShy[] = {"I have nothing to say to you.", "Do I know you? I think not."};
}

namespace Cards
{
    /** @brief The postcard one looks at while a scene is loaded, and what is written on it. */
    struct Card { const char* scene; const char* picture; const char* says; };
    inline constexpr Card kCards[] = {
        {"Scenes/Menu.cnascene", "37bd78dc-2ed9-52ac-82cf-87208c9f2827", "Orpheum Avenue in the evening"},
        {"Scenes/Intro.cnascene", "37bd78dc-2ed9-52ac-82cf-87208c9f2827", "Orpheum Avenue in the evening"},
        {"Scenes/Tale1.cnascene", "3930815a-a881-577a-a9b6-95c2f9175453", "1.  The Last Tram"},
        {"Scenes/Mission1.cnascene", "3930815a-a881-577a-a9b6-95c2f9175453", "1.  The Last Tram"},
        {"Scenes/Mission2.cnascene", "3dca28ed-491f-5d33-a00b-5e4de6e6ab29", "2.  A Cup of Rye"},
        {"Scenes/Tale3.cnascene", "a6b7a93a-a0f6-5641-96cd-994fc0d8a3ee", "3.  Harvest"},
        {"Scenes/Bar3.cnascene", "a6b7a93a-a0f6-5641-96cd-994fc0d8a3ee", "3.  Harvest"},
        {"Scenes/Mission3.cnascene", "a6b7a93a-a0f6-5641-96cd-994fc0d8a3ee", "3.  Harvest"},
        {"Scenes/Bar4.cnascene", "98f994ec-884f-5e04-b5b9-adb402e3b74d", "4.  Shore Road"},
        {"Scenes/Mission4.cnascene", "98f994ec-884f-5e04-b5b9-adb402e3b74d", "4.  Shore Road"},
        {"Scenes/Tale5.cnascene", "a6d930dd-0784-5785-a45c-685efd6f5a8a", "5.  The Quiet Car"},
        {"Scenes/Bar5.cnascene", "a6d930dd-0784-5785-a45c-685efd6f5a8a", "5.  The Quiet Car"},
        {"Scenes/Mission5.cnascene", "a6d930dd-0784-5785-a45c-685efd6f5a8a", "5.  The Quiet Car"},
        {"Scenes/Bar6.cnascene", "0cd6e792-bac2-5028-bc73-c39c0fc7bf2c", "6.  Inventory"},
        {"Scenes/Mission6.cnascene", "0cd6e792-bac2-5028-bc73-c39c0fc7bf2c", "6.  Inventory"},
        {"Scenes/Tale7.cnascene", "f922fdb7-e9bd-5bb8-ac86-4c678e07186e", "7.  Last Stop"},
        {"Scenes/Bar7.cnascene", "f922fdb7-e9bd-5bb8-ac86-4c678e07186e", "7.  Last Stop"},
        {"Scenes/Mission7.cnascene", "f922fdb7-e9bd-5bb8-ac86-4c678e07186e", "7.  Last Stop"},
        {"Scenes/FreeRide.cnascene", "12e11c16-9d55-52dd-8f3b-268f6eee8bf6", "Port Merrow: the Exchange"},
        {"Scenes/Tutorial.cnascene", "12e11c16-9d55-52dd-8f3b-268f6eee8bf6", "Port Merrow: the Exchange"},
        {"Scenes/FreeRideNight.cnascene", "242ec53c-0bc8-5ee0-b5fb-c44af3e6f352", "Port Merrow by night"},
        {"Scenes/FreeRideExtreme.cnascene", "242ec53c-0bc8-5ee0-b5fb-c44af3e6f352", "Port Merrow by night"},
        {"Scenes/Country.cnascene", "036f9dac-7811-5908-b140-598b6eea07ef", "Loon Lake: the boat house"},
    };
}
