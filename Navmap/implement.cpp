#include <navmap_core/NavMap.hpp>
#include <Eigen/Core>

#include <cstdint>
#include <cstddef>
#include <cmath>
#include <iostream>

using navmap::NavMap;
using navmap::NavCelId;

int main() {
    NavMap nm;

    // 1. Create surface
    std::size_t surf_idx = nm.create_surface("map");

    // 2. Create vertices
    uint32_t v0 = nm.add_vertex({0.f, 0.f, 0.f});
    uint32_t v1 = nm.add_vertex({1.f, 0.f, 0.f});
    uint32_t v2 = nm.add_vertex({1.f, 1.f, 0.f});
    uint32_t v3 = nm.add_vertex({0.f, 1.f, 0.f});

    // 3. Create triangles
    NavCelId c0 = nm.add_navcel(v0, v1, v2);
    NavCelId c1 = nm.add_navcel(v0, v2, v3);

    // 4. Assign triangles to surface
    nm.add_navcel_to_surface(surf_idx, c0);
    nm.add_navcel_to_surface(surf_idx, c1);

    // 5. Build geometry acceleration structures
    nm.rebuild_geometry_accels();

    // 6. Raycasting
    NavCelId hit_cid;
    float t = 0.f;
    Eigen::Vector3f hit_pt;

    bool hit = nm.raycast(
        Eigen::Vector3f(0.5f, 0.5f, 2.f),
        Eigen::Vector3f(0.f, 0.f, -1.f),
        hit_cid, t, hit_pt
    );

    if (hit) {
        std::cout << "Ray hit NavCel: " << hit_cid
                  << "\nDistance: " << t
                  << "\nPosition: " << hit_pt.transpose()
                  << '\n';
    }

    // 7. Create traversal cost layer
    nm.add_layer<float>(
        "cost", "Traversal cost", "", 0.f
    );

    nm.layer_set<float>("cost", c0, 1.f);
    nm.layer_set<float>("cost", c1, 5.f);

    float cost = nm.layer_get<float>("cost", c0);

    std::cout << "Cost of c0: " << cost << '\n';

    // 8. Sample traversal cost
    double sampled_cost = nm.sample_layer_at(
        "cost",
        Eigen::Vector3f(0.2f, 0.8f, 1.f),
        -1.f
    );

    if (!std::isnan(sampled_cost)) {
        std::cout << "Sampled cost: "
                  << sampled_cost << '\n';
    }

    // 9. Locate navigation cell
    std::size_t located_surf_idx;
    NavCelId located_cid;
    Eigen::Vector3f bary;
    Eigen::Vector3f locate_hit;

    bool located = nm.locate_navcel(
        Eigen::Vector3f(0.5f, 0.5f, 0.1f),
        located_surf_idx,
        located_cid,
        bary,
        &locate_hit
    );

    if (located) {
        std::cout << "Surface: " << located_surf_idx
                  << "\nNavCel: " << located_cid
                  << "\nBarycentric: " << bary.transpose()
                  << '\n';
    }

    // 10. Create occupancy layer
    nm.add_layer<uint8_t>(
        "occupancy", "Occupancy", "%", 0
    );

    // 11. Mark circular area
    nm.set_area<uint8_t>(
        Eigen::Vector3f(0.5f, 0.5f, 0.f),
        static_cast<uint8_t>(254),
        "occupancy",
        navmap::AreaShape::CIRCULAR,
        0.3f
    );

    // 12. Mark rectangular area
    nm.set_area<uint8_t>(
        Eigen::Vector3f(0.8f, 0.2f, 0.f),
        static_cast<uint8_t>(200),
        "occupancy",
        navmap::AreaShape::RECTANGULAR,
        0.35f
    );

    std::cout << "NavMap initialization completed.\n";

    return 0;
}
