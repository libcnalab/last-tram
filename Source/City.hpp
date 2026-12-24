// Written by Tools/make.py from Tools/kit/city.py: the measures of Port Merrow. Do not change it here.
#pragma once

namespace City
{
    inline constexpr int kColumns = 14, kRows = 6, kRiver = 7;
    /** @brief Which of the streets that run east and west cross the river, counted from the north. */
    inline constexpr bool kBridge[] = {true, false, true, false, true, false, false};
    inline constexpr float kStepX = 91.680f, kStepZ = 71.200f, kRoad = 12.00f, kWalk = 4.00f, kKerb = 0.15f, kLane = 1.95f, kElDeck = 7.35f;
    /** @brief What stands in each block, row by row from the north: H homes, R tenements, S shops, D downtown, P park, C church, T theatre, L police, Y depot, B the Blue Heron, W warehouses. */
    inline constexpr const char* kLayout[] = {"HHPCHHRVHHPHHR", "HSPPSRRVRSSRHH", "RSDDSSRVSDSRRH", "STDLDSYVSRWWRS", "RBSSSRWVRWWWWR", "WWWWWWWVWWWWWW"};
    struct Place { const char* name; float x, z; };
    inline constexpr Place kPlaces[] = {
        {"Bridge0", 687.60f, 0.00f},
        {"Bridge2", 687.60f, 142.40f},
        {"Bridge4", 687.60f, 284.80f},
        {"StationOrpheumN", 176.02f, 277.25f},
        {"StationOrpheumS", 103.02f, 292.35f},
        {"StationUnionN", 267.70f, 134.85f},
        {"StationUnionS", 194.70f, 149.95f},
        {"church", 320.88f, 58.20f},
        {"depot", 574.08f, 249.20f},
        {"garage", 124.48f, 317.20f},
        {"gate", 175.36f, 319.89f},
        {"heron", 129.84f, 292.20f},
        {"orpheum", 137.52f, 277.30f},
        {"park", 229.20f, 47.60f},
        {"precinct", 320.88f, 273.80f},
        {"yard", 138.48f, 315.60f},
    };
    inline constexpr float kTram[][2] = {{539.13f, 215.55f}, {540.69f, 215.69f}, {542.21f, 216.09f}, {543.63f, 216.76f}, {544.92f, 217.66f}, {546.02f, 218.76f}, {546.92f, 220.05f}, {547.59f, 221.47f}, {547.99f, 222.99f}, {548.13f, 224.55f}, {548.13f, 345.05f}, {547.99f, 346.61f}, {547.59f, 348.13f}, {546.92f, 349.55f}, {546.02f, 350.84f}, {544.92f, 351.94f}, {543.63f, 352.84f}, {542.21f, 353.51f}, {540.69f, 353.91f}, {539.13f, 354.05f}, {194.31f, 354.05f}, {192.75f, 353.91f}, {191.23f, 353.51f}, {189.81f, 352.84f}, {188.52f, 351.94f}, {187.42f, 350.84f}, {186.52f, 349.55f}, {185.85f, 348.13f}, {185.45f, 346.61f}, {185.31f, 345.05f}, {185.31f, 224.55f}, {185.45f, 222.99f}, {185.85f, 221.47f}, {186.52f, 220.05f}, {187.42f, 218.76f}, {188.52f, 217.66f}, {189.81f, 216.76f}, {191.23f, 216.09f}, {192.75f, 215.69f}, {194.31f, 215.55f}};
    inline constexpr float kEl[][2] = {{444.40f, 142.40f}, {446.59f, 142.57f}, {448.73f, 143.09f}, {450.76f, 143.93f}, {452.63f, 145.07f}, {454.30f, 146.50f}, {455.73f, 148.17f}, {456.87f, 150.04f}, {457.71f, 152.07f}, {458.23f, 154.21f}, {458.40f, 156.40f}, {458.40f, 270.80f}, {458.23f, 272.99f}, {457.71f, 275.13f}, {456.87f, 277.16f}, {455.73f, 279.03f}, {454.30f, 280.70f}, {452.63f, 282.13f}, {450.76f, 283.27f}, {448.73f, 284.11f}, {446.59f, 284.63f}, {444.40f, 284.80f}, {105.68f, 284.80f}, {103.49f, 284.63f}, {101.35f, 284.11f}, {99.32f, 283.27f}, {97.45f, 282.13f}, {95.78f, 280.70f}, {94.35f, 279.03f}, {93.21f, 277.16f}, {92.37f, 275.13f}, {91.85f, 272.99f}, {91.68f, 270.80f}, {91.68f, 156.40f}, {91.85f, 154.21f}, {92.37f, 152.07f}, {93.21f, 150.04f}, {94.35f, 148.17f}, {95.78f, 146.50f}, {97.45f, 145.07f}, {99.32f, 143.93f}, {101.35f, 143.09f}, {103.49f, 142.57f}, {105.68f, 142.40f}};
    /** @brief Where the streetcar stops. */
    inline constexpr float kTramStops[][2] = {{229.20f, 215.55f}, {412.56f, 215.55f}, {548.13f, 284.80f}, {504.24f, 354.05f}, {320.88f, 354.05f}, {185.31f, 284.80f}};
    /** @brief The middle of each station of the elevated. */
    inline constexpr float kElStops[][2] = {{231.20f, 142.40f}, {139.52f, 284.80f}};
    /** @brief What the map of the game shows, in metres of the town; and how large it lies on the window. */
    inline constexpr float kMapWest = -40.0f, kMapNorth = -58.0f, kMapEast = 1323.5f, kMapSouth = 663.2f, kMapWide = 1200.0f, kMapHigh = 634.7f;
    /** @brief The same of the sheet of the country north of the town; and where the town ends. */
    inline constexpr float kRegionWest = -382.2f, kRegionNorth = -2060.0f, kRegionEast = 1665.8f, kRegionSouth = 138.0f, kRegionWide = 596.3f, kRegionHigh = 640.0f, kNorth = -12.0f;
}

namespace Stock
{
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
    };
}
