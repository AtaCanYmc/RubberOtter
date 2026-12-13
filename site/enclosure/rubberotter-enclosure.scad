// RubberOtter Rev 1.2 Parametric Enclosure (OpenSCAD)
// Editable CAD source for Pro Micro (ATmega32U4) + HM-10 BLE + Pin 2 Haptic Motor
// + Pin 3 Confirm & Pin 4 E-Stop tactile switch cutouts.
// Export to STL or STEP via OpenSCAD / FreeCAD.

$fn = 32;
premium = true;  // Set false to inspect the original exterior.

// Primary dimensions (mm)
inner_length = 54.0;
inner_width  = 24.0;
inner_height = 14.0;
wall         = 2.0;
corner_r     = 2.5;

// Exterior finish only (mm). The seam and internal tools keep their original geometry.
lid_chamfer   = 0.9;
foot_chamfer  = 0.7;
reveal_length = 29.0;
reveal_depth  = 0.35;
reveal_height = 0.75;
reveal_z      = 4.6;

// Cutouts (mm)
usb_width    = 10.5;
usb_height   = 6.0;
btn_dia      = 4.2;   // 6x6mm tactile switch actuator clearance
confirm_x    = 16.0;  // Pin 3 Confirm button offset from USB edge
estop_x      = 32.0;  // Pin 4 E-Stop button offset from USB edge

module rounded_box(l, w, h, r) {
  hull() {
    for (x = [r, l - r], y = [r, w - r]) {
      translate([x, y, 0]) cylinder(h = h, r = r);
    }
  }
}

module crowned_box(l, w, h, r, bevel) {
  epsilon = 0.01;
  hull() {
    rounded_box(l, w, h - bevel, r);
    translate([bevel, bevel, h - epsilon])
      rounded_box(l - 2 * bevel, w - 2 * bevel, epsilon, r - bevel);
  }
}

module bottom_shell() {
  outer_l = inner_length + 2 * wall;
  outer_w = inner_width + 2 * wall;
  base_h  = inner_height * 0.55 + wall;

  difference() {
    if (premium)
      translate([0, 0, base_h]) mirror([0, 0, 1])
        crowned_box(outer_l, outer_w, base_h, corner_r, foot_chamfer);
    else
      rounded_box(outer_l, outer_w, base_h, corner_r);
    translate([wall, wall, wall])
      rounded_box(inner_length, inner_width, base_h, max(1.0, corner_r - wall));
    // USB connector cutout on X=0 face
    translate([-0.5, (outer_w - usb_width) / 2, wall + 1.5])
      cube([wall + 1.0, usb_width, usb_height]);
    if (premium)
      for (y = [reveal_depth - 1.4, outer_w - reveal_depth])
        translate([(outer_l - reveal_length) / 2, y, reveal_z])
          rounded_box(reveal_length, 1.4, reveal_height, 0.65);
  }
}

module top_shell() {
  outer_l = inner_length + 2 * wall;
  outer_w = inner_width + 2 * wall;
  top_h   = inner_height * 0.45 + wall;

  difference() {
    if (premium)
      crowned_box(outer_l, outer_w, top_h, corner_r, lid_chamfer);
    else
      rounded_box(outer_l, outer_w, top_h, corner_r);
    translate([wall, wall, -0.5])
      rounded_box(inner_length, inner_width, top_h - wall + 0.5, max(1.0, corner_r - wall));
    // Pin 3 Confirm button hole
    translate([wall + confirm_x, outer_w / 2, top_h - wall - 0.5])
      cylinder(h = wall + 1.0, d = btn_dia);
    // Pin 4 E-Stop button hole
    translate([wall + estop_x, outer_w / 2, top_h - wall - 0.5])
      cylinder(h = wall + 1.0, d = btn_dia);
  }
}

// Render both shells side by side for easy inspection/export
bottom_shell();
translate([0, inner_width + 2 * wall + 8, 0]) top_shell();
