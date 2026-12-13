// RubberOtter Rev 1.2 Parametric Enclosure (OpenSCAD)
// Editable CAD source for Pro Micro (ATmega32U4) + HM-10 BLE + Pin 2 Haptic Motor
// + Pin 3 Confirm & Pin 4 E-Stop tactile switch cutouts.
// Export to STL or STEP via OpenSCAD / FreeCAD.

$fn = 32;

// Primary dimensions (mm)
inner_length = 54.0;
inner_width  = 24.0;
inner_height = 14.0;
wall         = 2.0;
corner_r     = 2.5;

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

module bottom_shell() {
  outer_l = inner_length + 2 * wall;
  outer_w = inner_width + 2 * wall;
  base_h  = inner_height * 0.55 + wall;

  difference() {
    rounded_box(outer_l, outer_w, base_h, corner_r);
    translate([wall, wall, wall])
      rounded_box(inner_length, inner_width, base_h, max(1.0, corner_r - wall));
    // USB connector cutout on X=0 face
    translate([-0.5, (outer_w - usb_width) / 2, wall + 1.5])
      cube([wall + 1.0, usb_width, usb_height]);
  }
}

module top_shell() {
  outer_l = inner_length + 2 * wall;
  outer_w = inner_width + 2 * wall;
  top_h   = inner_height * 0.45 + wall;

  difference() {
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
