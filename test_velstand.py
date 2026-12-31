"""Offline semantics checks against the Task 02 model and upstream CPU controller."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import mujoco as mj
import numpy as np
import onnx

from scripts import infer

NAMES = """left_hip_yaw left_hip_roll left_hip_pitch left_knee left_ankle
neck_pitch head_pitch head_yaw head_roll right_hip_yaw right_hip_roll
right_hip_pitch right_knee right_ankle""".split()
HOME = np.array([0, -.0873, -.4579, -.0049, .453, .3491, .3491, 0, 0,
                 0, .0873, .4579, .0049, -.453], dtype=np.float32)
IDS = np.r_[0:9, 10:15]


class VelStand(unittest.TestCase):
    def setUp(self):
        infer.verify(infer.weights)  # Never fetch or replace the model.
        self.out = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(infer, "out", self.out))
        self.enterContext(redirect_stdout(StringIO()))
        self.m, self.d, self.p, self.bam = infer.setup()

    def test_observation_slots(self):
        d, p = self.d, self.p
        # Independent state fixture. No physics step with synthetic inputs.
        d.qpos[3:7] = [np.sqrt(.5), np.sqrt(.5), 0, 0]
        d.qpos[7+IDS] = HOME + np.arange(1, 15)*.001
        d.qvel[6+IDS] = np.arange(1, 15)*.1
        mj.mj_forward(self.m, d)
        d.sensor("imu_ang_vel").data[:] = [.7, -.3, .2]
        np.testing.assert_array_equal(p.last_action, np.zeros(14))
        p.last_action[:] = -np.arange(1, 15)*.01
        p.head_offset[:] = np.arange(1, 5)*.02
        p.body_cmd[:] = np.arange(1, 7)*.001
        p.set_vel_cmd(.001, -.002, .003)
        obs = p.get_observations()
        self.assertEqual(obs.dtype, np.float32)
        self.assertIs(p.ort_session, p.walking_session)
        expected = np.r_[.7, -.3, .2, 0, -1, 0, np.arange(1, 15)*.001,
                         np.arange(1, 15)*.1, -np.arange(1, 15)*.01,
                         .001, -.002, .003, np.arange(1, 5)*.02, np.arange(1, 7)*.001]
        np.testing.assert_allclose(obs, expected, atol=2e-7)

    def test_graph_and_feedback(self):
        graph = onnx.load(infer.weights).graph
        self.assertEqual([n.op_type for n in graph.node],
                         ["Sub", "Div"] + ["Gemm", "Elu"]*3 + ["Gemm"])
        params = {v.name: onnx.numpy_helper.to_array(v) for v in graph.initializer}
        mean, divisor = [params[n.input[1]].ravel() for n in graph.node[:2]]
        self.assertEqual(mean.size, 61)
        self.assertEqual(divisor.size, 61)
        self.assertTrue(np.all(divisor > 0))
        np.testing.assert_allclose(divisor[48:51], [.2076971, .1352055, .5119763])
        obs = self.p.get_observations()
        action = self.p.infer()
        np.testing.assert_array_equal(self.p.get_observations()[34:48], action)
        np.testing.assert_array_equal(self.p.walking_session.run(None, {"obs": obs[None]})[0][0],
                                      action)

    def test_joint_transmission_and_limits(self):
        m, p = self.m, self.p
        self.assertEqual(p.policy_joint_names, NAMES)
        np.testing.assert_array_equal(p.policy_actuators, IDS)
        np.testing.assert_array_equal(p.default_pose, HOME)
        np.testing.assert_array_equal(p.joint_qpos_indices, 7+IDS)
        np.testing.assert_array_equal(p.joint_qvel_indices, 6+IDS)
        ranges = [[-25,30], [-22,22]] + [[-90,90]]*3 + [
            [-90,60], [-90,90], [-170,170], [-25,25], [-5,30],
            [-30,25], [-22,22]] + [[-90,90]]*3
        np.testing.assert_allclose(np.rad2deg(m.jnt_range[m.actuator_trnid[:,0]]), ranges)
        self.assertTrue(m.jnt_limited[1:].all())
        # Check routing outside the yaw range without stepping that target.
        a = np.linspace(-.8, .8, 14, dtype=np.float32)
        p.apply_action(a)
        np.testing.assert_allclose(p.bam_delay.command, np.insert(HOME+a, 9, -np.pi/36))
        np.testing.assert_array_equal(self.bam.q_target, self.d.qpos[7:])

    def test_motor_and_delay(self):
        m, d, p, b = self.m, self.d, self.p, self.bam
        self.assertFalse(m.actuator_ctrllimited.any())
        self.assertTrue(m.actuator_forcelimited.all())
        np.testing.assert_allclose(m.actuator_forcerange[:,1], 1.03591386)
        np.testing.assert_array_equal(m.actuator_gear[:,0], np.ones(15))
        for field in (m.actuator_dyntype, m.actuator_biastype, m.actuator_gaintype):
            self.assertFalse(field.any())
        act = b.model.actuator
        self.assertEqual(act.kp, 200)
        np.testing.assert_array_equal(np.flatnonzero(b.model.current_limit.value == 1),
                                      [2, 3, 5, 12, 13])
        rng = np.random.default_rng(42)
        history = [b.q_target.copy()]*6
        for step in range(12):
            if step % 4 == 0:
                p.apply_action(p.infer())
            history.append(p.bam_delay.command.copy())
            p.bam_delay.apply(b)
            np.testing.assert_array_equal(b.q_target, history[-1-rng.integers(3,7)])
            # Check the pre-solver voltage law independently of BAM's methods.
            q, dq = d.qpos[7:], d.qvel[6:]
            vin = max(6., 7.4 - .1*np.abs(d.ctrl).sum())
            kt, resistance = b.model.kt.value, b.model.R.value
            emf = kt*dq
            span = np.sqrt(emf**2 + 4*vin*resistance*b.model.current_limit.value)
            duty = np.clip((b.q_target-q)*200*.0028773775022263564,
                           (emf-span)/(2*vin), (emf+span)/(2*vin))
            torque = kt*(vin*np.clip(duty, -1, 1)-emf)/resistance
            b.update()
            np.testing.assert_allclose(d.ctrl, torque, atol=1e-12)
            quat, gyro = d.qpos[3:7].copy(), d.qvel[3:6].copy()
            mj.mj_step(m, d)
            np.testing.assert_allclose(d.xquat[p.trunk_base_id], quat, atol=1e-12)
            np.testing.assert_allclose(d.sensor("imu_ang_vel").data, gyro, atol=1e-12)
            np.testing.assert_allclose(d.actuator_force, np.clip(d.ctrl, *m.actuator_forcerange.T))
        self.assertFalse(np.allclose(gyro, d.qvel[3:6]))
        self.assertAlmostEqual(d.time, .06)

    def test_runner_cadence(self):
        # Execute the existing stand scenario and observe actual inference times.
        p = self.p
        times = []
        original = p.infer

        def record():
            times.append(self.d.time)
            return original()

        with patch.object(infer, "setup", return_value=(self.m, self.d, p, self.bam)), \
             patch.object(p, "infer", record):
            infer.run("stand", infer.cfg["twists"]["stand"])
        self.assertEqual(self.m.opt.timestep, .005)
        np.testing.assert_allclose(times, np.arange(400)/50, atol=1e-12)
        self.assertAlmostEqual(self.d.time, 8)
